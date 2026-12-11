# OpportunityOS — REST API Reference (`docs/API.md`)

Base path: `/api/v1` (OpenAPI interactive schema served at `/api/v1/docs`).
All authenticated endpoints use `HttpOnly` cookie sessions (`opportunityos_session`) plus Origin/Referer CSRF validation on unsafe methods.

## Health
- `GET /health`, `GET /api/v1/health` — Returns DB connectivity, dialect (`sqlite` or `postgresql`), worker mode, and active AI provider status.

## Authentication (`/api/v1/auth`)
- `POST /auth/register` — Register student account (Argon2id hashed password, sets cookie).
- `POST /auth/login` — Authenticate student or admin (rate-limited).
- `POST /auth/logout` — Clears session cookie.
- `GET /auth/me` — Returns `{ authenticated, user }`.

## Profile & Skills (`/api/v1/profiles`)
- `GET /profiles/me` — Returns full profile bundle, preferences, skills, missing eligibility fields, and completion %.
- `PATCH /profiles/me` — Progressively update location, branch, degree, year, optional age/nationality, interests, goals, availability.
- `PUT /profiles/me/preferences` — Update categories, modes, free-only, stipend, quiet hours, notification frequency.
- `POST /profiles/me/skills`, `DELETE /profiles/me/skills/{id}` — Add/update/remove student skills.
- `GET /profiles/me/export` — Export profile + skills + achievements summary as Markdown.

## Opportunity Radar (`/api/v1/opportunities`, `/api/v1/saved`)
- `GET /opportunities` — Query params: `q`, `category`, `topic`, `country`, `state`, `city`, `mode`, `deadline_window`, `event_date_from`, `event_date_to`, `free_only`, `has_stipend`, `beginner_friendly`, `source_platform`, `eligibility_status`, `include_expired`, `sort` (`relevance|nearest_deadline|recently_added|event_date|source_freshness`), `page`, `page_size`.
- `GET /saved` — User's saved opportunities ordered by nearest deadline.
- `GET /opportunities/{id}` — Full opportunity detail, provenance, requirements, and eligibility report.
- `GET /opportunities/{id}/eligibility` — Recomputes and returns deterministic `EligibilityReportResponse`.
- `POST /opportunities/{id}/save`, `DELETE /opportunities/{id}/save` — Save / unsave.
- `POST /opportunities/{id}/dismiss` — Hide listing from user feed.
- `POST /opportunities/{id}/report` — Submit moderation report.
- `POST /opportunities/submit` — Submit public HTTPS listing URL (SSRF-validated) into `pending_review`.
- `POST /opportunities/{id}/prepare?template_days=7` — Creates tailored `LearningRoadmap`, starter `Task`, and `Application`.

## Productivity OS
- **Applications**: `GET/POST /applications`, `PATCH/DELETE /applications/{id}`.
- **Tasks**: `GET/POST /tasks`, `PATCH/DELETE /tasks/{id}`, `POST /tasks/{id}/subtasks`, `POST /tasks/{id}/subtasks/{sub_id}/toggle`.
- **Calendar**: `GET/POST /calendar/events`, `DELETE /calendar/events/{id}`, `GET /calendar/weekly-plan`, `GET /calendar/export.ics`.
- **Inbox**: `GET/POST /inbox/items`, `PATCH/DELETE /inbox/items/{id}`, `POST /inbox/items/{id}/convert`.
- **Learning**: `GET/POST /learning/roadmaps`, `PATCH /learning/roadmaps/{id}`, `POST /learning/roadmaps/{id}/resources`, `PATCH /learning/roadmaps/{id}/resources/{res_id}`, `GET /learning/roadmaps/{id}/export-markdown`.
- **Teams & Achievements**: `GET/POST /teams`, `POST /teams/{id}/members`, `GET /teams/candidates`, `GET/POST /achievements`, `DELETE /achievements/{id}`.
- **Dashboard & Notifications**: `GET /dashboard`, `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`.

## AI Assistant (`/api/v1/assistant`)
- `POST /assistant/chat` — Executes scoped read tools + active AI provider (`none|openai|gemini`), logs redacted `AgentRun`, returns pending `ActionApproval` drafts.
- `GET /assistant/runs`, `GET /assistant/approvals`.
- `POST /assistant/approvals/{id}/approve`, `POST /assistant/approvals/{id}/reject`.

## Sources, Settings & Admin (`/api/v1/sources`, `/api/v1/settings`, `/api/v1/admin`)
- `GET /sources` — Public connector metadata and auth readiness (no secrets).
- `GET /settings/integrations` — Honest integration setup matrix.
- `GET /sources/runs`, `POST /sources/sync?source_key=...` — **Admin RBAC required**.
- `GET /admin/overview`, `GET /admin/review`, `POST /admin/review/{opp_id}` — **Admin RBAC required**.
