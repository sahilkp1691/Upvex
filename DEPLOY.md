# Deploying Upvex (B2B production)

## Services

| Service | Role |
| --- | --- |
| FastAPI (`api`) | HTTP API on `:8000` |
| Celery worker | Lesson/quiz generation |
| Celery beat | Daily streak job |
| Redis | Celery broker |
| Postgres | App data (Supabase pooler or managed Postgres) |
| Supabase Auth | JWT auth |
| OpenRouter | Lesson / quiz / evaluator models |
| Stripe | Seat billing |
| Frontend | SvelteKit SPA (Vercel or Node host) |

## Quick start (Docker Compose)

1. Copy `.env.example` → `backend/.env` and fill production values.
2. Set at minimum:
   - `APP_ENV=production`
   - `DEV_AUTH_BYPASS=false`
   - `CELERY_TASK_ALWAYS_EAGER=false`
   - `DATABASE_URL` (asyncpg)
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET` (or JWKS)
   - `OPENROUTER_API_KEY`
   - `CORS_ORIGINS` = your frontend origin(s)
   - `INVITE_ALLOWLIST` and/or `INVITE_CODES` for design-partner gate
   - `STRIPE_*` when billing is live
3. Run:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

4. Confirm `GET /health` returns `status: ok` and `db: ok`.
5. Build/deploy frontend with `VITE_API_URL` and Supabase keys.
6. Grant platform admins via `UPDATE users SET is_admin = true WHERE email = '...'`.

## Invite gate

When `INVITE_ALLOWLIST` or `INVITE_CODES` is non-empty, new sessions must match an allowlisted email **or** present a valid invite code (header `X-Invite-Code` / stored after `/api/invite/validate`). Leave both empty to keep signup open.

## Contact form

`POST /api/contact` stores every submission in `contact_inquiries`. Set `RESEND_API_KEY`, `CONTACT_TO_EMAIL`, and a verified `CONTACT_FROM_EMAIL` to also email the inbox. Platform admins can read the queue at `/admin/inquiries` when email is not configured.

## Observability

- Structured request logging via FastAPI middleware (method, path, status, duration_ms).
- Generation failures are stored on `generated_content.error` and surfaced in admin review.
- Compose healthcheck hits `/health`.
