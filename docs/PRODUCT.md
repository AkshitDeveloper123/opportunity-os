# OpportunityOS — Product Specification (`docs/PRODUCT.md`)

## Positioning
- **Name**: OpportunityOS
- **Tagline**: *Never miss an opportunity. Never lose track of what matters.*
- **Primary Audience**: Undergraduate engineering students across branches (CSE, IT, AI/DS, ECE, EE, Mechanical, Civil, Chemical, Biotechnology, Instrumentation, Aerospace, Other) and academic years.
- **Geographic Focus**: India-first (city/state filtering, IST-friendly formatting, INR prize/fee support) with international online and multi-country extensibility.
- **Long-Term Identity**: Agentic Student Operating System — uniting discovery, eligibility clarity, applications, preparation, time management, collaboration, and achievement history.

## Product Principles
1. **Useful without AI**: Core search, filtering, deterministic eligibility matching, tasks, calendar, applications, manual inbox capture, and prep templates function completely when `AI_PROVIDER=none`.
2. **Honest Provenance**: Every external listing preserves its `source_platform`, `official_source_url`, `registration_url`, `last_checked_at`, and `verification_status`. Fictional seed records always display `Sample listing` (`is_demo_data=true`).
3. **Eligibility Is Not Relevance**: Eligibility answers *"Can I participate based on hard rules?"* (`eligible`, `likely_eligible`, `uncertain`, `not_eligible`), whereas Relevance ranks topic, skill, mode, location, cost, and career-goal fit (`0–100` transparent breakdown). Unknown fields keep eligibility `uncertain`, never `eligible`.
4. **Explainability**: Every opportunity shows passed, failed, and unknown eligibility criteria plus a concrete `"Why this matches you"` summary referencing real profile fields.
5. **Controlled Agent Autonomy**: Reading/searching/drafting is autonomous; creating/updating user tasks or reminders requires user approval; external side effects (submitting applications, sending messages) require explicit user action.
6. **Privacy & Security by Design**: Minimal personal collection (nationality/age only optional for eligibility), strict per-user server isolation, HttpOnly session cookies, and no third-party credentials stored or claimed without real OAuth/API setup.

## Core Modules
1. **Opportunity Radar (`/discover`, `/opportunities/[id]`, `/saved`)**: Hackathon-first discovery across 10 categories with rich filters, sorting, pagination, save/hide/report, eligibility audit, and "Prepare for this".
2. **Applications Tracker (`/applications`)**: 9-stage pipeline (`discovered` → `interested` → `preparing` → `applying` → `submitted` → `selected` → `completed` / `rejected` / `withdrawn`) linked to tasks and opportunities.
3. **Tasks & Calendar (`/tasks`, `/calendar`)**: Priorities, subtasks, effort estimates, weekly/monthly views, suggested weekly plan from user availability, and valid `.ics` export preserving date-only vs timed events.
4. **Unified Inbox Capture (`/inbox`)**: Paste announcements/URLs/excerpts, extract fields (AI or deterministic parser), review & confirm before creating tasks or opportunity submissions, plus honest Gmail/Outlook/WhatsApp integration boundary cards.
5. **Learning & Preparation Centre (`/learning`)**: Skill-gap breakdown (known gaps vs unknown proficiencies), editable milestones, 3/7/30-day planning templates, grounded resources, and portable Markdown AI context export.
6. **Controlled AI Assistant (`/assistant`)**: Natural-language query and planning over real user & opportunity data with user-approved action drafts and redacted tool audit trail.
7. **Dashboard & Notifications (`/dashboard`)**: Actionable deadlines, closing-soon items, category/pipeline analytics computed from real records, and configurable in-app notifications with quiet hours & digest controls.
8. **Teams, Profile & Achievements (`/teams`, `/profile`, `/onboarding`, `/settings`)**: Local project teams linked to opportunities, progressive engineering profile, verifiable/user-entered achievement portfolio with export, and integration setup panels.
9. **Admin & Source Health (`/admin/sources`, `/admin/review`)**: Role-gated connector sync triggers, run logs, quality metrics, and submission/duplicate curation queue.
