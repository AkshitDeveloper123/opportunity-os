# OpportunityOS — Architecture Overview (`docs/ARCHITECTURE.md`)

## High-Level Topology (Modular Monolith + Worker)
```
Browser (Next.js App Router, React 19, Tailwind v4, shadcn/ui)
   │  Same-origin proxy (/api/v1/*) + HttpOnly session cookies
   ▼
FastAPI Backend (/api/v1/*)
   ├── Core Layer (Config, Argon2id Auth, Origin CSRF, Rate Limits, SSRF Guard)
   ├── Service Layer (Eligibility, Connectors, AI Tools, Calendar ICS, Workflows)
   └── SQLAlchemy 2.x ORM + Alembic
          ├── Primary: PostgreSQL 16+ (via psycopg 3 in Docker/Prod)
          └── Local Fallback: SQLite 3.50+ (when Docker/Postgres unavailable)

Background Execution
   ├── Celery Worker + Celery Beat + Redis 7 (when REDIS_URL reachable)
   └── In-Process Sync Fallback (when Redis unavailable; runs identical idempotent services)

External & AI Integrations (Server-Side Only)
   ├── Hackalendar Public JSON API (https://hackalendar.com/api/events)
   ├── Brabble Listings API (https://brabble.ai/api/listings, optional BRABBLE_API_KEY)
   └── AI Adapter (AI_PROVIDER=none | openai | gemini)
```

## Key Architectural Patterns
1. **Strict Layer Separation**:
   - FastAPI route handlers (`app/api/v1/*.py`) validate auth, parse Pydantic schemas, and delegate to `app/services/*.py`. No raw SQL or business logic in route modules.
   - Database sessions are injected per-request via `Depends(get_db)` and scoped to `current_user.id` in service queries.
2. **Same-Origin API Proxying in Next.js**:
   - `frontend/next.config.ts` rewrites `/api/v1/:path*` to `BACKEND_INTERNAL_URL` (default `http://127.0.0.1:8000/api/v1/:path*`).
   - Browser requests stay on `http://localhost:3000`, avoiding cross-port cookie friction while retaining `HttpOnly` + `SameSite=Lax` security and Origin/Referer validation.
3. **Server Components + Focused Client Islands**:
   - Navigation shell and metadata use Next.js App Router layouts; interactive filters, Kanban/pipeline boards, calendar grid, chat assistant, and forms live in clean Client Components backed by `src/lib/api.ts`.
4. **Deterministic Core First**:
   - Search (`SQL LIKE/ILIKE` + structured filters), eligibility rules (`EligibilityService`), relevance scoring, 3/7/30-day learning templates, and weekly plan recommendations operate deterministically with zero external API keys required.
5. **Idempotent Ingestion Pipeline**:
   - Connectors implement `BaseConnector.fetch_records()` returning normalized candidates + raw source payloads.
   - `IngestionService` hashes raw payloads (`raw_record_hash`), generates deduplication fingerprints (`source_platform` + external ID or normalized title+date+organiser), stores immutable `source_records`, and upserts canonical `opportunities` without clobbering manual admin verification overrides.
6. **Controlled AI Tool Execution**:
   - User-scoped tool registry exposes only read/search/draft tools (`search_opportunities`, `get_opportunity_details`, `check_eligibility`, `get_student_profile`, `get_upcoming_deadlines`, `create_task_draft`, `generate_preparation_plan`).
   - Mutating actions return an `action_approvals` pending card; execution only happens upon explicit `POST /api/v1/assistant/approvals/{id}/approve`.
