# AGENTS.md — Canonical Agent Instructions for OpportunityOS

## What OpportunityOS Is
OpportunityOS is a full-stack **Agentic Student Operating System** built for engineering undergraduates (initial focus: India, supporting global online opportunities via an extensible multi-country schema).
Tagline: *Never miss an opportunity. Never lose track of what matters.*

First-release modules:
1. **Authentication & Progressive Student Profile** (onboarding, branch/semester, skills, preferences)
2. **Opportunity Radar** (hackathons strongest, plus internships, competitions, workshops, conferences, research, fellowships, scholarships, open-source, other)
3. **Deterministic Eligibility & Explainable Matching** (`eligible`, `likely_eligible`, `uncertain`, `not_eligible` — missing profile or requirement data never becomes `eligible`)
4. **Source Connectors** (Hackalendar public API, optional Brabble API with `BRABBLE_API_KEY`, admin/student submission review queue)
5. **Student Productivity OS** (Applications tracker, Tasks & subtasks, Weekly/Monthly Calendar + `.ics` export, Unified Manual Inbox Capture, Learning & Prep Roadmaps, Teams, Achievements, In-app Notifications)
6. **Controlled AI Assistant** (`AI_PROVIDER=none|openai|gemini`, strict Pydantic-validated structured outputs, user-scoped read tools, explicit user approval for state-mutating drafts)
7. **Admin & Source Health** (RBAC-protected source connector status, sync history, submission/duplicate review queue)

## Tech Stack
- **Frontend (`frontend/`)**: Next.js App Router (TypeScript strict), React, Tailwind CSS v4, shadcn/ui, Lucide React, Recharts, React Hook Form + Zod, Vitest + React Testing Library, Playwright.
- **Backend (`backend/`)**: Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `psycopg[binary]` (PostgreSQL primary, SQLite portable local fallback when Docker/Postgres is unavailable), Argon2id password hashing (`argon2-cffi`), Celery + Redis (with in-process fallback when Redis is absent), Ruff, Pytest.
- **AI SDKs**: Official `openai` (Responses API / `responses.parse`) and `google-genai` (`client.models.generate_content` with `response_schema`), plus `AI_PROVIDER=none` deterministic mode.

## Repository Layout
- `backend/app/core/` — Config, database engine/session, Argon2id + signed HttpOnly cookie auth, CSRF origin check, SSRF URL validator, structured logging, rate limiting.
- `backend/app/models/` — SQLAlchemy 2.x ORM models (all 29 core entities).
- `backend/app/schemas/` — Pydantic v2 request/response schemas.
- `backend/app/services/` — Business logic separated from FastAPI route handlers (`eligibility_service.py`, `connectors/`, `ai/`, etc.).
- `backend/app/api/v1/` — Versioned REST endpoints (`/api/v1/...`).
- `backend/app/worker/` — Celery app and idempotent background tasks.
- `backend/alembic/` — Database migrations (compatible with PostgreSQL and SQLite).
- `frontend/src/app/` — App Router pages (`(auth)`, `onboarding`, `(app)` routes including `/admin/*`).
- `frontend/src/components/` — Reusable UI primitives (`ui/`), layout shell, and domain modules.
- `docs/` — Product, architecture, data model, API, integrations, security, decisions, build log, and learning guide.

## Important Commands
- Backend tests: `cd backend && .venv/Scripts/python -m pytest`
- Backend lint: `cd backend && .venv/Scripts/python -m ruff check .`
- Alembic migrate: `cd backend && .venv/Scripts/python -m alembic upgrade head`
- Seed local database: `cd backend && .venv/Scripts/python -m app.seed`
- Frontend lint & typecheck: `cd frontend && npm run lint && npm run typecheck`
- Frontend unit tests: `cd frontend && npm run test`
- Frontend production build: `cd frontend && npm run build`
- Playwright E2E: `cd frontend && npm run test:e2e`

## Core Engineering & Product Rules
1. **Do not rewrite working features without approval** — make surgical, verified changes and preserve existing tests and contracts.
2. **Eligibility vs Relevance**: Never treat missing eligibility data or empty country lists as `eligible`. Unknown must remain `uncertain` with explicit missing-field reasons.
3. **Honest Provenance & Labeling**: Sample/fictional records must keep `is_demo_data=true` and display a visible "Sample listing" badge. Live records must retain source platform, `official_source_url`, `registration_url`, and `last_checked_at`.
4. **No Fake Integrations**: Never claim Gmail, Outlook, WhatsApp, email notifications, or AI ran when credentials/integrations are absent. Display honest "Not connected / Setup required" states.
5. **Security Boundaries**:
   - Auth uses HttpOnly signed session cookies + origin/CSRF validation on unsafe methods; never store auth tokens in `localStorage`.
   - Every query and mutation enforces server-side user ownership (`current_user.id`) or admin RBAC (`role == 'admin'`).
   - Outbound URL submission/fetching must pass SSRF validation (HTTPS/HTTP public hosts only; block loopback, private, link-local, metadata IPs).
   - Never pass arbitrary SQL, shell commands, or unrestricted filesystem access to LLMs.
   - Never commit `.env`, API keys, tokens, or real user credentials.
6. **Code Hygiene**: Keep functions small and typed, avoid duplicated business logic, run lint/typecheck/tests after changes, and update `docs/BUILD_LOG.md` at phase milestones.
