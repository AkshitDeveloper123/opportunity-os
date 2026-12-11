# Next Phase Prompt: Production Hardening & Postgres Parity Verification
Review `AGENTS.md` and `docs/SECURITY.md`.
Task: Run Alembic migrations and the full Pytest suite against a containerized PostgreSQL 16 + Redis 7 instance (`docker compose up -d postgres redis`), verify Celery Beat worker scheduling, configure HTTPS `SESSION_COOKIE_SECURE=true` behind a reverse proxy, and audit `.env` rotation before deploying beyond local development.
