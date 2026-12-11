# OpportunityOS

**Never miss an opportunity. Never lose track of what matters.**

OpportunityOS is a full-stack **Agentic Student Operating System** for undergraduate engineering students (India-first with international online support). It unifies opportunity discovery, deterministic eligibility verification, explainable relevance ranking, application tracking, tasks/subtasks, `.ics` calendar export, manual inbox capture, learning roadmaps, student teams, achievement logging, and a strictly scoped AI assistant.

---

## 1. What OpportunityOS Does
- **Opportunity Radar (`/discover`, `/opportunities/[id]`, `/saved`)**: Hackathon-strong discovery across 10 student opportunity categories with backend search, filtering, sorting, non-repeating pagination, save/hide/report persistence, and URL submission review.
- **Deterministic Eligibility & Explainable Matching**: Evaluates hard requirements (`eligible`, `likely_eligible`, `uncertain`, `not_eligible`) separately from weighted relevance (`0–100`). Missing student fields or unstated source countries remain `uncertain`—never `eligible`.
- **Source Connectors**: Built-in **Hackalendar** public JSON API connector (`https://hackalendar.com/api/events`), optional **Brabble Listings API** connector (`BRABBLE_API_KEY`), and clearly labelled fictional **Sample listings** (`is_demo_data=true`).
- **Student Productivity OS**: 9-stage Applications Tracker (`/applications`), Tasks & Subtasks (`/tasks`), Weekly/Monthly Calendar + RFC 5545 `.ics` export + read-only weekly plan (`/calendar`), Manual Inbox Capture (`/inbox`), 3/7/30-day Learning Roadmaps with grounded docs (`/learning`), Teams (`/teams`), Profile & Achievements (`/profile`), Dashboard analytics (`/dashboard`), and In-App Notifications (`/settings`).
- **Controlled AI Assistant (`/assistant`)**: Works without any API key (`AI_PROVIDER=none` deterministic mode) or with official **OpenAI** (`responses.parse`) / **Google GenAI** (`google-genai`) adapters. State-mutating proposals require explicit user approval before execution.
- **Admin & Source Health (`/admin/sources`, `/admin/review`)**: Role-protected connector health, manual sync trigger, ingestion run logs, and submission/report/duplicate moderation queue.

---

## 2. Architecture Overview
- **Frontend (`frontend/`)**: Next.js 16 (App Router, TypeScript strict), React 19, Tailwind CSS v4, Radix UI primitives, Lucide React, Recharts, Vitest + Testing Library, Playwright. Same-origin rewrites proxy `/api/v1/*` to FastAPI (`BACKEND_INTERNAL_URL`).
- **Backend (`backend/`)**: Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Argon2id password hashing (`argon2-cffi`), HttpOnly HMAC-signed session cookies + Origin/Referer CSRF protection, SSRF URL validation, `icalendar`, `httpx`, `slowapi`, Ruff, Pytest.
- **Database & Worker**: PostgreSQL 16 + Redis 7 + Celery Beat via `docker-compose.yml`, with a zero-container local fallback (SQLite + synchronous in-process task execution) when Docker/Postgres/Redis are unavailable on the host.

---

## 3. Prerequisites & Supported Versions
- **Node.js**: 20+ or 24 LTS (tested on `v24.19.0`, `npm 11.17.0`)
- **Python**: 3.12+ (tested on `3.14.7`) + `uv` (or standard `venv` + `pip`)
- **Optional (Recommended for production parity)**: Docker Desktop + Docker Compose (PostgreSQL 16 + Redis 7)

---

## 4. Setup Instructions From a Fresh Clone

```bash
# 1. Create environment configuration
cp .env.example .env

# 2. Backend virtual environment & dependencies
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
# macOS / Linux:
# .venv/bin/pip install -e ".[dev]"

# 3. Frontend dependencies
cd ../frontend
npm install
```

*(On Windows ARM64 hosts where native `@next/swc` or `rollup` `.node` binaries are restricted by Application Control, `frontend/scripts/next-run.mjs` automatically selects the installed `@next/swc-wasm-nodejs` WASM fallback with `--webpack` and `rollup` uses `@rollup/wasm-node`.)*

---

## 5. Environment Configuration (`.env` from `.env.example`)
Copy `.env.example` to `.env` at the repository root (or inside `backend/.env`). **Never commit `.env` or API keys.**
- Set `SESSION_SECRET` to a random 32+ character string.
- Choose database mode:
  - Docker PostgreSQL: `DATABASE_URL=postgresql+psycopg://opportunityos:opportunityos@localhost:5432/opportunityos`
  - Local SQLite fallback (default): `DATABASE_URL=sqlite:///./data/opportunityos.db`

---

## 6. Start PostgreSQL and Redis (Docker) or Use Local Fallback
If Docker is available:
```bash
docker compose up -d postgres redis
```
If Docker is **not** installed (e.g. local Windows/offline setup), leave `DATABASE_URL=sqlite:///./data/opportunityos.db` and `REDIS_URL=` empty in `.env`. Browsing, migrations, seeding, and manual connector syncs all work without Docker containers.

---

## 7. Run Migrations and Seed Data
```bash
cd backend
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.seed
```
To reset the **local development** SQLite database cleanly and re-seed:
```bash
cd backend
.venv/Scripts/python -m app.seed --reset
```

---

## 8. Start the FastAPI Server
```bash
cd backend
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

---

## 9. Start the Background Worker & Scheduler (Optional with Redis)
When Redis is running (`REDIS_URL=redis://localhost:6379/0`):
```bash
cd backend
.venv/Scripts/python -m celery -A app.worker.celery_app worker -B --loglevel=info
```
Without Redis, run an on-demand CLI sync or use the Admin `/admin/sources` UI manual trigger:
```bash
cd backend
.venv/Scripts/python -m app.worker.tasks sync --source hackalendar
```

---

## 10. Start Next.js Frontend
```bash
cd frontend
npm run dev
```

---

## 11. Local URLs
- **Frontend Application**: `http://localhost:3000`
- **FastAPI Backend**: `http://127.0.0.1:8000`
- **Interactive OpenAPI Docs**: `http://127.0.0.1:8000/api/v1/docs`
- **Health Check**: `http://127.0.0.1:8000/api/v1/health`

---

## 12. Seeded Local Demo Credentials (Development Only)
> **Warning**: These local development credentials are strictly for local exploration and must never be used in production.

| Role | Email | Default Password (`.env` overridable) |
| :--- | :--- | :--- |
| Demo Student | `student@opportunityos.local` | `StudentDemo!2026` (`DEMO_STUDENT_PASSWORD`) |
| Demo Teammate 1 | `priya@opportunityos.local` | `StudentDemo!2026` |
| Demo Teammate 2 | `rohan@opportunityos.local` | `StudentDemo!2026` |
| Seeded Admin | `admin@opportunityos.local` | `AdminDemo!2026` (`DEMO_ADMIN_PASSWORD`) |

---

## 13. Connecting External Opportunity Sources
- **Hackalendar (`https://hackalendar.com/api/events`)**: Enabled by default (`HACKALENDAR_ENABLED=true`), no API key required. Trigger sync from `/admin/sources` or `python -m app.worker.tasks sync --source hackalendar`.
- **Brabble (`https://brabble.ai/api/listings`)**: Optional. Obtain a free API key at `https://brabble.ai/developers`, set `BRABBLE_API_KEY=brbl_...` in `.env`, and sync via `/admin/sources` or worker. Respects the 1,000 requests/day quota via scheduled/manual caching (never polled on page views).

---

## 14. Configuring Optional AI Providers
Default is `AI_PROVIDER=none` (deterministic local mode). To enable model-backed structured outputs:
- **OpenAI**: Set `AI_PROVIDER=openai` and `OPENAI_API_KEY=...` (uses official `openai` SDK `responses.parse`).
- **Gemini**: Set `AI_PROVIDER=gemini` and `GEMINI_API_KEY=...` (uses official `google-genai` SDK `models.generate_content` with `response_schema`).

---

## 15. Configuring Optional SMTP Email & Mailbox Integrations
- **Email Notifications**: Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM` in `.env`. Without SMTP, in-app notifications remain active and settings clearly show Email as Not connected.
- **Gmail / Outlook / WhatsApp**: Inbox manual paste capture works immediately. Mailbox OAuth (`GOOGLE_CLIENT_ID`, `MICROSOFT_CLIENT_ID`) shows honest "Not connected / Setup required" boundaries when absent; passwords are never requested and personal WhatsApp groups are never scraped.

---

## 16. Troubleshooting
- **Backend port 8000 busy**: Start uvicorn with another port and update `BACKEND_INTERNAL_URL` in `.env`.
- **SQLAlchemy Cython DLL blocked on Windows**: Pin `"sqlalchemy>=2.0.36,<2.1.0"` as configured in `backend/pyproject.toml`.
- **Next.js SWC native `.node` blocked on Windows**: `frontend/scripts/next-run.mjs` automatically switches to `@next/swc-wasm-nodejs` + `--webpack`.
- **Playwright browsers missing**: Run `cd frontend && npx playwright install chromium`.

---

## 17. Running Tests, Lint, Typechecks & Resetting Data
```bash
# Backend
cd backend
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m pytest

# Frontend
cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
npm run test:e2e
```
On Windows PowerShell, convenience scripts are available in `scripts/seed.ps1`, `scripts/dev.ps1`, and `scripts/test.ps1` (or `Makefile` targets on Unix/macOS).

---

## 18. Implementation Status & Honest Boundaries
- **Implemented**: Full auth/RBAC, progressive student profile, 30-table schema + Alembic, Opportunity Radar (search, filters, sort, pagination, save/hide/report/submit), deterministic eligibility + relevance breakdown, Hackalendar & optional Brabble ingestion + fixtures, Applications Tracker, Tasks/Subtasks, Calendar + `.ics` + Weekly Plan, Manual Inbox Capture + Review Convert, 3/7/30-day Learning Roadmaps + Markdown Export, Teams, Achievements, Dashboard Recharts, Notifications, AI Provider layer (`none`/`openai`/`gemini`) + Approvals + Audit Runs, Admin Source Health & Moderation Queue.
- **Requires External Credentials**: Brabble live feed (`BRABBLE_API_KEY`), OpenAI/Gemini LLM responses (`OPENAI_API_KEY` / `GEMINI_API_KEY`), SMTP email delivery (`SMTP_*`), Dockerized Postgres/Redis (when moving off local SQLite/in-process fallback), and Gmail/Outlook OAuth.
- **Future Work**: Automated OAuth token lifecycle for Gmail/Outlook mailbox ingestion, scheduled SMTP digest worker, and multi-university verified student badge flows.
