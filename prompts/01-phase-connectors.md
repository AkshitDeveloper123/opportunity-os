# Next Phase Prompt: Additional Permitted Source Connectors
Review `AGENTS.md`, `docs/INTEGRATIONS.md`, and `backend/app/services/connectors/`.
Task: Verify whether a new hackathon or internship platform offers an official, permitted public JSON/RSS API or feed (never scrape login-protected or anti-bot sites). If permitted, implement a `BaseConnector` subclass with unit tests from saved fixtures, register it in `opportunity_sources` and `ingestion.py`, and document rate limits and attribution in `docs/INTEGRATIONS.md`.
