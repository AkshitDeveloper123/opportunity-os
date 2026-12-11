# Developer Learning Guide (`docs/LEARNING_GUIDE.md`)

Welcome to the **OpportunityOS** codebase! This guide explains how key engineering patterns are wired together so an undergraduate engineer can understand, extend, and own the system.

## 1. How a Request Flows End-to-End
1. **Browser -> Next.js Proxy**: Client components call `/api/v1/...` via `frontend/src/lib/api.ts` with `credentials: "include"`. `frontend/next.config.ts` proxies `/api/v1/*` to FastAPI (`http://127.0.0.1:8000`) so browser cookies stay same-origin.
2. **FastAPI Middleware (`backend/app/main.py`)**: Assigns `X-Request-ID`, enforces `Origin`/`Referer` CSRF protection on mutations, sets security headers, and routes to `/api/v1`.
3. **Dependencies (`backend/app/api/deps.py`)**: `get_current_user` reads the `HttpOnly` cookie, verifies the HMAC-SHA256 signature & expiration, and loads the `User`.
4. **Services (`backend/app/services/`)**: Route handlers delegate all business logic and SQLAlchemy queries to service modules, keeping HTTP concerns separate from domain rules.

## 2. Why Eligibility & Relevance Are Separate (`eligibility_service.py`)
Students often ask *"Can I apply?"* vs *"Is this worth my time?"*. Merging those into a single percentage creates dangerous false confidence.
- **Eligibility** is deterministic boolean/range evaluation (`eligible`, `likely_eligible`, `uncertain`, `not_eligible`). If an opportunity omits `open_to_all_countries` and `eligible_countries`, it **must** remain `uncertain`.
- **Relevance** (`0–100`) ranks preferences (category, topics, skills, mode, city, free/stipend, beginner fit) and always includes an Explore fallback so students aren't trapped in a filter bubble.

## 3. How Ingestion Avoids Duplicates (`services/connectors/`)
- Each upstream event produces two SHA-256 hashes:
  - `raw_record_hash`: detects whether the exact upstream payload changed since the last sync (`skipped` if unchanged).
  - `dedup_fingerprint`: normalized hash of `(title, organiser, event_date)` used to link/update canonical opportunities without creating duplicate rows.

## 4. How the Controlled AI Assistant Works (`services/ai/`)
- The LLM never touches the database directly. Instead, Python tools fetch strictly user-scoped context (`get_student_profile`, `search_opportunities`, `get_upcoming_deadlines`).
- When `AI_PROVIDER=none`, `_run_deterministic_assistant` builds answers directly from those tool outputs.
- Any state mutation (creating a task or roadmap) is saved as a pending `ActionApproval` row and executes **only** after the student clicks **Approve**.

## 5. First Five Files to Read
1. `AGENTS.md` — Canonical architecture, commands, and non-negotiable engineering invariants.
2. `backend/app/models/entities.py` — Complete 30-table relational data model.
3. `backend/app/services/eligibility_service.py` — Deterministic eligibility rules and transparent relevance scoring.
4. `backend/app/services/connectors/ingestion.py` — Normalization, raw record retention, and deduplication.
5. `frontend/src/app/(app)/discover/page.tsx` — End-to-end Opportunity Radar UI wired to filters, pagination, and actions.
