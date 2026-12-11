# Engineering Decisions Log (`docs/DECISIONS.md`)

This document records major architectural and dependency decisions, including documented fallbacks where host tooling imposes constraints.

## D-001: Database — PostgreSQL Primary with Portable SQLite Local Fallback
- **Target Architecture**: PostgreSQL 16+ via `SQLAlchemy 2.x` + `psycopg` (v3 binary) + `Alembic`, provisioned via `docker-compose.yml`.
- **Observed Host Constraint (2026-12-11)**: Inspecting the local Windows 11 ARM64 environment revealed neither `docker`, `psql`, nor `redis-server` is installed on the host. `sqlite3` (3.50.4) is available natively inside Python 3.14.7.
- **Decision**: Keep PostgreSQL (`postgresql+psycopg://...`) as the primary configured database in `docker-compose.yml` and production settings, **and** implement a first-class SQLite fallback (`sqlite:///./data/opportunityos.db`) using portable SQLAlchemy 2.x column types (`Uuid`, `JSON`, `DateTime(timezone=True)`, `String`-backed constrained enums) so that the exact same ORM models, Alembic migrations, seed scripts, FastAPI server, and Pytest suite run cleanly both in Dockerized Postgres and locally without Docker.
- **Honesty Principle**: Documentation and `/admin/sources` / `/settings` status endpoints explicitly report the active database engine (`postgresql` vs `sqlite`) without ever claiming Docker containers are running when they are not.

## D-002: Background Jobs — Celery + Redis with Synchronous In-Process Fallback
- **Target Architecture**: Celery 5.x worker + Celery Beat with Redis 7 as broker/result backend.
- **Decision**: Implement `app/worker/celery_app.py` and `app/worker/tasks.py` for scheduled connector syncs and reminder checks when `REDIS_URL` is configured and reachable. When `REDIS_URL` is unset or Redis is unreachable (such as local host mode without Docker), browsing remains 100% functional, `/admin/sources` reports `worker_mode: "in_process_fallback"` honestly, and admin/manual refresh runs the exact same idempotent ingestion service directly with full `source_sync_runs` tracking.

## D-003: Authentication & CSRF Protection
- **Decision**: Passwords hashed using **Argon2id** (`argon2-cffi`). Sessions use signed, expiring HMAC-SHA256 tokens stored in `HttpOnly`, `SameSite=Lax` cookies (`opportunityos_session`) rather than `localStorage`.
- **Cross-Origin / Proxy Strategy**: Because Next.js (`localhost:3000`) and FastAPI (`localhost:8000`) run on distinct local ports, Next.js rewrites `/api/v1/*` to the FastAPI backend (`http://127.0.0.1:8000/api/v1/*`) in `next.config.ts` so browser requests remain **same-origin** (`localhost:3000`). In addition, FastAPI enforces strict `Origin`/`Referer` verification on unsafe methods (`POST`, `PUT`, `PATCH`, `DELETE`) when cookie auth is present, plus explicit CORS allowlisting for direct local API calls.

## D-004: Separate Eligibility Status vs. Relevance Score
- **Decision**: Eligibility (`eligible`, `likely_eligible`, `uncertain`, `not_eligible`) and Relevance (`0–100` transparent weighted breakdown) are computed independently by `app/services/eligibility_service.py`. Missing student profile attributes or missing opportunity constraints yield `uncertain` (never `eligible`). Relevance weights are explicitly configurable and returned alongside a human-readable `"Why this matches you"` explanation.

## D-005: AI Provider Abstraction & `AI_PROVIDER=none`
- **Decision**: Define `AIProvider` interface in `app/services/ai/base.py` supporting `none`, `openai` (via official `openai` SDK `responses.parse`), and `gemini` (via official `google-genai` SDK `models.generate_content` with `response_schema`). In `AI_PROVIDER=none`, all deterministic search, eligibility, inbox structured forms, 3/7/30-day learning templates, and scoped assistant tools continue working cleanly, and UI banners clearly report that LLM generation is disabled rather than fabricating AI output.

## D-006: Frontend Stack Versions
- **Inspected Environment**: Node.js `v24.19.0`, npm `11.17.0`.
- **Decision**: Use Next.js 16 (App Router, TypeScript strict), React 19, Tailwind CSS v4 (`@tailwindcss/postcss`, `@import "tailwindcss"`), `shadcn/ui` primitives customized for OpportunityOS's refined light academic/productivity palette, `lucide-react`, `recharts`, `react-hook-form` + `zod`, `vitest` + `@testing-library/react`, and `@playwright/test`.
