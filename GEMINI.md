# GEMINI.md

Read [AGENTS.md](./AGENTS.md) first — it is the canonical engineering instruction file for **OpportunityOS**.

Key documentation references:
- Architecture & stack rationale: [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) and [docs/DECISIONS.md](./docs/DECISIONS.md)
- Schema & ER diagram: [docs/DATA_MODEL.md](./docs/DATA_MODEL.md)
- API contracts: [docs/API.md](./docs/API.md)
- External connectors & honest integration boundaries: [docs/INTEGRATIONS.md](./docs/INTEGRATIONS.md)
- Security threat model & rules: [docs/SECURITY.md](./docs/SECURITY.md)
- Build progress & resume state: [docs/BUILD_LOG.md](./docs/BUILD_LOG.md)

Gemini / Antigravity notes:
- Use current `google-genai` SDK (`from google import genai`) for Gemini integrations; never use deprecated `google-generativeai`.
- Respect Windows PowerShell / `uv` / `backend/.venv` paths on this host and verify every build/test command directly before reporting.
