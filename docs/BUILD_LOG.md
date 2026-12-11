# OpportunityOS — Build Log (`docs/BUILD_LOG.md`)

## Phase 0 — Environment Inspection & Master Plan (2026-12-11)

### 1. Environment Inspection Results
- **Workspace**: `C:\Users\workp\Developer\08 - Agentic Coding\Study Forge - Deepseek Version` (verified empty at start).
- **OS / Architecture**: Windows (ARM64 host, x64 CPython build).
- **Node.js / npm**: Node `v24.19.0`, npm `11.17.0`.
- **Python / uv**: Python `3.14.7` (`C:\Users\workp\AppData\Local\Python\pythoncore-3.14-64\python.exe`), `uv 0.12.5`. Verified `py -m venv` works cleanly and `uv pip install --dry-run` resolves all 72 backend packages (`fastapi`, `sqlalchemy`, `alembic`, `psycopg[binary]`, `argon2-cffi`, `celery`, `redis`, `openai`, `google-genai`, `httpx`, `icalendar`, `pytest`, `ruff`, `slowapi`) cleanly.
- **Git**: `2.55.0.windows.5`.
- **Docker / Postgres / Redis**: Not installed on this host (`docker`, `psql`, `redis-server` absent). Native `sqlite3` `3.50.4` available.
  - Mitigation: `docker-compose.yml` + `psycopg[binary]` + Celery/Redis will be built cleanly for containerized PostgreSQL/Redis environments, alongside a verified local SQLite + in-process fallback (documented in `docs/DECISIONS.md`).
- **Live External Schema Verification**:
  - Inspected `https://hackalendar.com/api` and `https://hackalendar.com/api/events?limit=10`: confirmed `{ data, meta }` shape, `meta.hasMore`, `meta.nextOffset`, `temporalPrecision`, `timezone`, nullable `city`/`cityLabel`/`countryCode`/`prizePool`/`registrationDeadline`, `mode` (`in_person`, `online`, `hybrid`), `picked`/`pickedAt`, `lastVerifiedAt`.
  - Verified Brabble `/api/listings` docs (`Authorization: Bearer` / `x-api-key`, `hub`, `city`, `limit`, `{ refreshedAt, origin, total, count, offset, limit, listings, attribution, docs }`, 1,000 req/day rate limit).

### 2. Implementation Phases & Gate Plan
- **Phase 0**: Inspect environment, lock dependency versions, write `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/BUILD_LOG.md`.
- **Phase 1**: Scaffold `backend/` (`uv`/`py -m venv`, FastAPI, SQLAlchemy, Alembic, structured logging, `/health` & `/api/v1/health`), `frontend/` (Next.js App Router, Tailwind v4, shadcn/ui), `docker-compose.yml`, `.env.example`, `.gitignore`. Verify empty app boots cleanly.
- **Phase 2**: Implement all 29+ relational entities, Alembic initial migration, Argon2id + HttpOnly cookie auth + CSRF origin middleware, progressive profile CRUD, and deterministic idempotent seed script (demo student, demo admin, and varied clearly labelled fictional sample opportunities exercising every edge case). Verify via Pytest CRUD + isolation tests.
- **Phase 3**: Build frontend design system (refined light theme with deep navy ink, cool indigo brand accent, emerald positive, amber urgency, restrained violet AI accents), responsive desktop/tablet/mobile AppShell, sidebar, topbar, toasts, dialogs, empty/loading/error states, and all 17 core routes.
- **Phase 4**: Implement Opportunity Radar (`/discover`, `/opportunities/[id]`, `/saved`), full server-side search/filter/sort/cursor-or-offset pagination without duplicates, save/unsave/hide/report persistence, deterministic eligibility + explainable match breakdown, and "Prepare for this" roadmap bundle action.
- **Phase 5**: Implement `BaseConnector`, `HackalendarConnector`, optional `BrabbleConnector` (`BRABBLE_API_KEY`), normalization, deduplication fingerprinting, `source_records` raw retention, Celery + Redis worker + Beat schedule + manual fallback sync, fixture tests, and clear live vs sample labeling.
- **Phase 6**: Implement Applications tracker, Tasks + Subtasks, Weekly/Monthly Calendar + valid `.ics` export + suggested weekly plan, Manual Inbox Capture + review-to-convert workflow, Learning & Preparation Centre (skill gap analysis, 3/7/30-day templates, grounded resources, portable Markdown prompt export), Teams, Achievements + profile summary export, Dashboard with computed Recharts analytics, and Notifications centre + quiet hours / digest settings.
- **Phase 7**: Implement `AIProvider` (`none`, `openai`, `gemini`), structured extraction for Inbox & Assistant, narrowly scoped user-authorized tools (`search_opportunities`, `get_opportunity_details`, `check_eligibility`, `get_student_profile`, `get_upcoming_deadlines`, `create_task_draft`, `generate_preparation_plan`), explicit approval cards (`action_approvals`), redacted `agent_runs` history, and evaluation tests.
- **Phase 8**: Implement RBAC-protected `/admin/sources` & `/admin/review` (connector health, manual sync trigger, ingestion run logs, submission review queue, approve/reject/expire/merge duplicate tools), `/settings` integration cards (Gmail/Outlook/WhatsApp/SMTP honest states), and observability/metrics endpoints.
- **Phase 9**: Full backend Pytest, Ruff, frontend Vitest, ESLint, TypeScript `tsc --noEmit`, `next build`, and all 12 Playwright E2E flows + desktop/mobile screenshot visual inspection & polish.
- **Phase 10**: Final documentation audit (`README.md`, `docs/*`, `prompts/*`, GitHub Actions CI) and honest handoff summary.

### Current Status
- **Phase 0 & Phase 1 Completed**: Environment inspected, Next.js 16.5.1 + Tailwind v4 + Radix UI + Vitest 3.2.7 + Playwright 1.66.0 configured (with automatic `@next/swc-wasm-nodejs` and `@rollup/wasm-node` fallbacks for Windows ARM64 Application Control), FastAPI + SQLAlchemy 2.0.59 + Alembic + Ruff + Pytest configured.
- **Phase 2 Completed**: 30 relational tables, Alembic migration `c9cc9a9d1241`, Argon2id + HMAC-SHA256 HttpOnly cookie auth with Origin/Referer CSRF check, progressive profile/skills/preferences APIs, deterministic `EligibilityService`, and idempotent `app.seed`.
- **Phase 3 & Phase 4 Completed**: Light-theme Student OS design system, responsive sidebar/mobile drawer AppShell, Opportunity Radar (`/discover`, `/opportunities/[id]`, `/saved`) with full backend filtering/sorting/non-repeating pagination, SSRF-guarded URL submission, save/hide/report persistence, and "Prepare for this" bundle action.
- **Phase 5 Completed**: `HackalendarConnector` (verified live sync fetching 4 events), optional `BrabbleConnector`, raw `source_records` retention, SHA-256 deduplication, Celery Beat + in-process fallback worker, and fixture parser tests.
- **Phase 6 Completed**: Applications Tracker, Tasks & Subtasks, Calendar + RFC 5545 `.ics` export + read-only weekly plan, Manual Inbox Capture + review-to-convert + honest Gmail/Outlook/WhatsApp boundary cards, 3/7/30-day Learning Roadmaps + Markdown prompt export, Teams, Achievements + profile summary export, Dashboard Recharts analytics, and Notifications.
- **Phase 7 Completed**: `AIProvider` (`none` deterministic mode, `openai` Responses API `responses.parse`, `gemini` `google-genai` `response_schema`), narrowly scoped user tools, pending `ActionApproval` gate, redacted `AgentRun` audit trail, and SQL/shell injection guard.
- **Phase 8 Completed**: RBAC-protected `/admin/sources` and `/admin/review` (submission moderation, expire/reject/approve, duplicate merge), plus `/settings` notifications and integration setup matrix.
- **Phase 9 & Phase 10 Completed (Final Verification)**:
  - Backend: `ruff check .` (0 errors), `pytest` (17 passed across 7 test files).
  - Live Hackalendar CLI sync verified (`status: success`, `fetched: 4`, `created: 4`).
  - Frontend: `eslint` (0 errors), `tsc --noEmit` (0 errors), `vitest run` (4 passed across 2 test files), `next build` (all 21 routes compiled cleanly).
  - Playwright E2E (`msedge` channel): `1 passed` covering all 12 critical student & admin flows, zero console/page errors, mobile viewport (`390x844`) zero overflow, and visual screenshot verification.
