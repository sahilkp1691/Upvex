from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_database_url(url: str) -> str:
    """Supabase/Railway paste often uses postgresql://; async engine needs +asyncpg."""
    url = url.strip().strip('"').strip("'")
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Core
    app_name: str = "Upvex"
    app_env: str = "development"  # development | production
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:5174"

    # Database — Supabase Postgres in prod/dev-with-keys, local Postgres otherwise
    database_url: str = "postgresql+asyncpg://upvex:upvex@localhost:5432/upvex"

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_db_url(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_database_url(v)
        return v

    # Supabase Auth
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""  # legacy HS256 secret; if empty, JWKS (RS256/ES256) is used

    # Dev-mode auth bypass: any request without a Bearer token acts as a local dev user.
    # NEVER enable in production.
    dev_auth_bypass: bool = False

    # Celery / Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_task_always_eager: bool = False  # run tasks inline (no worker/redis needed) for local dev

    # OpenRouter — model per task type (cost/quality tunable independently)
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    model_lesson_generation: str = "anthropic/claude-sonnet-4.5"
    model_quiz_generation: str = "anthropic/claude-sonnet-4.5"
    model_diagnostic_evaluator: str = "openai/gpt-4.1-mini"

    # Invite gate (design partners). Empty = open access.
    invite_allowlist: str = ""  # comma-separated emails
    invite_codes: str = ""  # comma-separated codes

    # Platform (Upvex) admins — emails always get is_admin on upsert.
    platform_admin_emails: str = "sahil.kp1691@gmail.com,sahilpansare1691@gmail.com"

    # Stripe seat billing
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_team: str = ""  # price_… for Team £79/seat/mo (GBP)
    stripe_price_business: str = ""  # price_… for Business £129/seat/mo (GBP)
    stripe_success_url: str = "http://localhost:5173/org/billing?checkout=success"
    stripe_cancel_url: str = "http://localhost:5173/org/billing?checkout=cancel"
    public_app_url: str = "http://localhost:5173"

    # Soft seat defaults before Stripe checkout
    default_seat_limit: int = 5

    # Contact form. Inquiries are always stored. Email sends only when both are set.
    # CONTACT_FROM_EMAIL must be a sender Resend has verified for your domain.
    resend_api_key: str = ""
    contact_to_email: str = ""
    contact_from_email: str = "Upvex <onboarding@resend.dev>"

    # Company course builds (upload → AI skill graph)
    upload_dir: str = "uploads"
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB per file
    max_files_per_course: int = 15
    max_org_topics_trial: int = 3
    max_org_topics_team: int = 5
    max_org_topics_business: int = 25
    model_curriculum_builder: str = "anthropic/claude-sonnet-4.5"

    # Knowledge graph runtime: "memory" (default, free, always works) or "age"
    # (Apache AGE Postgres extension when self-hosting; falls back to memory).
    graph_engine: str = "memory"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def invite_allowlist_set(self) -> set[str]:
        return {e.strip().lower() for e in self.invite_allowlist.split(",") if e.strip()}

    @property
    def invite_codes_set(self) -> set[str]:
        return {c.strip() for c in self.invite_codes.split(",") if c.strip()}

    @property
    def platform_admin_emails_set(self) -> set[str]:
        return {e.strip().lower() for e in self.platform_admin_emails.split(",") if e.strip()}

    @property
    def invite_gate_enabled(self) -> bool:
        return bool(self.invite_allowlist_set or self.invite_codes_set)

    @property
    def sync_database_url(self) -> str:
        """Database URL for synchronous contexts (Celery workers)."""
        return self.database_url.replace("+asyncpg", "+psycopg2").replace(
            "+aiosqlite", ""
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
