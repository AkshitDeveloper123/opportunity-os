# CLAUDE.md

Read [AGENTS.md](./AGENTS.md) first — it is the canonical engineering instruction file for **OpportunityOS**.

Key documentation references:
- Architecture & stack rationale: [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) and [docs/DECISIONS.md](./docs/DECISIONS.md)
- Schema & ER diagram: [docs/DATA_MODEL.md](./docs/DATA_MODEL.md)
- API contracts: [docs/API.md](./docs/API.md)
- External connectors & honest integration boundaries: [docs/INTEGRATIONS.md](./docs/INTEGRATIONS.md)
- Security threat model & rules: [docs/SECURITY.md](./docs/SECURITY.md)
- Build progress & resume state: [docs/BUILD_LOG.md](./docs/BUILD_LOG.md)

Tool-specific reminder: Before editing existing modules, run the relevant test suite (`pytest`, `vitest`, or `playwright`), avoid altering working code unnecessarily, and preserve honest provenance (`is_demo_data`) and eligibility (`uncertain` vs `eligible`) semantics.
