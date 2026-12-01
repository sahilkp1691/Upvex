import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .database import engine
from .migrations import run_migrations
from .routes import api_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("upvex")


def _on_railway() -> bool:
    return bool(
        os.environ.get("RAILWAY_ENVIRONMENT")
        or os.environ.get("RAILWAY_PROJECT_ID")
        or os.environ.get("RAILWAY_SERVICE_ID")
    )


def _assert_runtime_config() -> None:
    """Fail fast with a clear message when deploy env is misconfigured."""
    db = settings.database_url
    local_db = "localhost" in db or "127.0.0.1" in db
    # Direct db.<ref>.supabase.co is IPv6-only; Railway has no outbound IPv6.
    if "db." in db and "supabase.co" in db and "pooler.supabase.com" not in db:
        raise RuntimeError(
            "DATABASE_URL uses the Supabase direct host (IPv6). "
            "Railway cannot open outbound IPv6 connections. "
            "In Supabase → Connect, copy the Session pooler URI "
            "(host ends with pooler.supabase.com, port 5432), "
            "use scheme postgresql+asyncpg://, and set that as DATABASE_URL."
        )
    if _on_railway() and local_db:
        raise RuntimeError(
            "Running on Railway but DATABASE_URL points at localhost. "
            "Set DATABASE_URL to your Supabase session-pooler URI."
        )
    if local_db and settings.app_env == "production":
        raise RuntimeError(
            "DATABASE_URL points at localhost but APP_ENV=production. "
            "Set DATABASE_URL to your Supabase session-pooler URI."
        )
    if local_db:
        logger.warning(
            "DATABASE_URL targets localhost (%s).",
            db.split("@")[-1] if "@" in db else db,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Bind the HTTP server first so /health can pass, then migrate.

    Awaiting migrations before yield kept the port closed; any slow/failed DB
    connect made Railway report 'service unavailable' for the whole window.
    """
    _assert_runtime_config()
    logger.info(
        "Starting %s (env=%s, db_host=%s, railway=%s)",
        settings.app_name,
        settings.app_env,
        settings.database_url.split("@")[-1] if "@" in settings.database_url else "(unset)",
        _on_railway(),
    )
    app.state.db_ready = False

    async def _migrate() -> None:
        try:
            await run_migrations()
            app.state.db_ready = True
            logger.info("Startup migrations complete")
        except Exception:
            logger.exception(
                "Startup migrations failed — cannot reach the database. "
                "Check DATABASE_URL (Supabase session pooler, pooler.supabase.com)."
            )
            os._exit(1)

    migrate_task = asyncio.create_task(_migrate())
    try:
        yield
    finally:
        migrate_task.cancel()
        with suppress(asyncio.CancelledError):
            await migrate_task
        await engine.dispose()


app = FastAPI(title="Upvex API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    if request.url.path != "/health":
        logger.info(
            "%s %s -> %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
    response.headers["X-Response-Time-Ms"] = str(duration_ms)
    return response


app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health():
    db_ok = False
    db_error = None
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:  # noqa: BLE001 — surface health failure, don't crash
        db_error = str(exc)
        logger.warning("Health DB check failed: %s", exc)
    status = "ok" if db_ok else "degraded"
    return {
        "status": status,
        "app": settings.app_name,
        "env": settings.app_env,
        "db_ready": bool(getattr(app.state, "db_ready", False)),
        "db": "ok" if db_ok else "error",
        "db_error": db_error,
        "invite_gate": settings.invite_gate_enabled,
        "openrouter_configured": bool(settings.openrouter_api_key),
        "stripe_configured": bool(settings.stripe_secret_key),
    }
