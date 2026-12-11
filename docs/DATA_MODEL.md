# OpportunityOS — Data Model (`docs/DATA_MODEL.md`)

All tables use UUID primary keys, explicit foreign-key `ON DELETE` rules, UTC timestamps, and portable SQLAlchemy 2.x types compatible with both PostgreSQL (`psycopg`) and local fallback SQLite.

## Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o| student_profiles : "has profile"
    users ||--o| user_preferences : "has preferences"
    users ||--o{ user_skills : "lists skills"
    skills ||--o{ user_skills : "referenced by"

    opportunity_sources ||--o{ source_sync_runs : "logs runs"
    opportunity_sources ||--o{ source_records : "stores raw records"
    opportunity_sources ||--o{ opportunities : "originates"
    opportunities ||--o{ source_records : "linked raw payload"

    opportunities ||--o{ opportunity_tags : "tagged with"
    opportunities ||--o| opportunity_requirements : "eligibility rules"
    opportunities ||--o{ opportunity_skills : "requires skills"
    skills ||--o{ opportunity_skills : "required by"

    users ||--o{ saved_opportunities : "saves"
    opportunities ||--o{ saved_opportunities : "saved by"
    users ||--o{ dismissed_opportunities : "hides or reports"
    opportunities ||--o{ dismissed_opportunities : "dismissed by"
    users ||--o{ eligibility_assessments : "evaluated for"
    opportunities ||--o{ eligibility_assessments : "assessment of"
    opportunities ||--o{ opportunity_reports : "reported in"

    users ||--o{ applications : "tracks"
    opportunities ||--o{ applications : "applied to"
    users ||--o{ tasks : "owns"
    applications ||--o{ tasks : "linked tasks"
    tasks ||--o{ task_subtasks : "contains"
    users ||--o{ calendar_events : "schedules"
    tasks ||--o{ calendar_events : "scheduled block"

    users ||--o{ inbox_items : "captures"
    users ||--o{ learning_roadmaps : "studies"
    opportunities ||--o{ learning_roadmaps : "prepares for"
    learning_roadmaps ||--o{ learning_resources : "curates"

    users ||--o{ notifications : "receives"
    users ||--o{ agent_runs : "invokes"
    agent_runs ||--o{ action_approvals : "proposes"
    users ||--o{ teams : "leads"
    teams ||--o{ team_members : "includes"
    users ||--o{ achievements : "records"
    users ||--o{ audit_events : "audited"
```

## Key Relationships & Invariants

1. **Identity, Profile & Preferences (`users`, `student_profiles`, `user_preferences`, `skills`, `user_skills`)**:
   - A `user` has at most one `student_profile` and one `user_preferences` row.
   - `nationality`, `age`, and `age_band` remain nullable so students are never forced to enter sensitive fields unless checking restricted opportunities.
2. **Opportunity Catalogue & Provenance (`opportunity_sources`, `source_sync_runs`, `source_records`, `opportunities`, `opportunity_tags`, `opportunity_requirements`, `opportunity_skills`)**:
   - Every ingested external opportunity maps back to an `opportunity_sources` row and immutable `source_records` payload with `raw_record_hash` and `dedup_fingerprint`.
   - `opportunities.is_demo_data` explicitly separates fictional sample records from live synced records.
   - `opportunities.is_date_only` and `opportunities.temporal_precision` preserve calendar-only dates without inventing fake timezones.
   - `opportunity_requirements.open_to_all_countries` (`true` | `false` | `null`) guarantees an empty `eligible_countries` list is **never** misinterpreted as worldwide eligibility (`null` stays `uncertain`).
3. **User-Specific Opportunity State (`saved_opportunities`, `dismissed_opportunities`, `eligibility_assessments`, `opportunity_reports`)**:
   - Every save, dismiss, eligibility cache, and report is scoped to `user_id`.
4. **Student Productivity OS (`applications`, `tasks`, `task_subtasks`, `calendar_events`, `inbox_items`, `learning_roadmaps`, `learning_resources`, `teams`, `team_members`, `achievements`, `notifications`)**:
   - All productivity entities carry `user_id` (or `owner_user_id` on `teams`) enforced server-side on every query and mutation.
5. **Controlled AI & Auditing (`agent_runs`, `action_approvals`, `audit_events`)**:
   - `agent_runs` stores redacted prompts, tool call names/outcomes, and source freshness (`live_source` | `cached_source` | `sample_data`).
   - State-changing AI proposals wait in `action_approvals` (`pending` → `approved` → `executed` or `rejected`).
