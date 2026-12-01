"""Destructive clean slate: wipe public schema, re-migrate/seed, re-grant admins.

Usage (from backend/ with venv active):
  python -m scripts.reset_db
"""

from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

from sqlalchemy import select, text

# Allow `python -m scripts.reset_db` from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import async_session_factory, engine  # noqa: E402
from app.migrations import run_migrations  # noqa: E402
from app.models import User  # noqa: E402

ADMIN_EMAILS = (
    "sahil.kp1691@gmail.com",
    "sahilpansare1691@gmail.com",
)

UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploads"


async def wipe_schema() -> None:
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO postgres"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
        # Supabase roles (ignore if missing on local docker)
        for role in ("anon", "authenticated", "service_role"):
            await conn.execute(
                text(f"DO $$ BEGIN GRANT USAGE ON SCHEMA public TO {role}; EXCEPTION WHEN undefined_object THEN NULL; END $$")
            )


async def grant_admins() -> None:
    async with async_session_factory() as db:
        users = (
            await db.execute(select(User).where(User.email.in_(ADMIN_EMAILS)))
        ).scalars().all()
        # Users only exist after they sign in again; create stubs if auth ids unknown — skip.
        # Prefer updating whoever already exists; also mark any matching email when re-upserted later.
        for u in users:
            u.is_admin = True
            print(f"  admin granted: {u.email}")
        await db.commit()
        if not users:
            print("  (no matching user rows yet — sign in once, then re-run grant or set is_admin manually)")


def clear_uploads() -> None:
    if not UPLOADS_DIR.exists():
        return
    for child in UPLOADS_DIR.iterdir():
        if child.name.startswith("."):
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    print(f"  cleared {UPLOADS_DIR}")


async def main() -> None:
    print("WARNING: wiping public schema and reseed…")
    await wipe_schema()
    print("  schema wiped")
    await run_migrations()
    print("  migrations + seed applied")
    await grant_admins()
    clear_uploads()
    print("done")


if __name__ == "__main__":
    asyncio.run(main())
