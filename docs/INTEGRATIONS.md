# External Integrations & Honest Boundaries (`docs/INTEGRATIONS.md`)

OpportunityOS never fakes third-party integrations, scrapes login-protected pages, or bypasses anti-bot controls. Every integration states its live configuration status transparently.

## 1. Hackalendar Public JSON API (Active, Keyless)
- **Endpoint**: `GET https://hackalendar.com/api/events`
- **Adapter**: `backend/app/services/connectors/hackalendar.py`
- **Pagination & Schema**: Uses `meta.hasMore` and `meta.nextOffset`. Preserves `startAt`, `endAt`, `temporalPrecision`, nullable `timezone` (never invented for date-only events), `mode` (`in_person|online|hybrid`), `url`, `registrationUrl`, `organizer`, `picked`, and `lastVerifiedAt`.
- **Eligibility Handling**: If country or participant rules are absent, `open_to_all_countries` remains `None` so opportunities stay honestly `uncertain`.

## 2. Brabble Listings API (Optional Key)
- **Endpoint**: `GET https://brabble.ai/api/listings`
- **Adapter**: `backend/app/services/connectors/brabble.py`
- **Configuration**: Set `BRABBLE_API_KEY` (`Authorization: Bearer ...`).
- **Rate Limit Discipline**: Free tier allows 1,000 req/day (midnight IST reset). OpportunityOS never calls Brabble during user page loads; ingestion runs strictly via scheduled worker or explicit admin sync trigger and records `x-ratelimit-remaining`. When unset, the connector skips cleanly without erroring out the UI.

## 3. Other Platforms (Devpost, MLH, Devfolio, Unstop)
- OpportunityOS does **not** scrape login-protected or anti-bot-gated portals. Students and admins can submit public official HTTPS URLs via `/discover` or `/inbox` for review in `/admin/review`.

## 4. AI Providers (`AI_PROVIDER=none|openai|gemini`)
- **`none` (Default)**: Deterministic search, eligibility checks, inbox field extraction, 3/7/30-day templates, and scoped assistant tool summaries work locally with zero keys. UI clearly labels deterministic mode.
- **`openai`**: Uses official `openai` Python SDK `client.responses.parse(..., text_format=AssistantStructuredOutput)`.
- **`gemini`**: Uses official `google-genai` SDK `client.models.generate_content(..., config=GenerateContentConfig(response_schema=AssistantStructuredOutput))`.

## 5. Email (SMTP), Gmail, Outlook & WhatsApp
- **SMTP Email**: Disabled unless `SMTP_HOST` and `SMTP_FROM` are configured; in-app notifications operate independently.
- **Gmail & Outlook**: Shown honestly as *"Not connected (setup required)"* unless server OAuth client credentials are configured. OpportunityOS never asks users for raw mailbox passwords.
- **WhatsApp**: OpportunityOS explicitly states personal WhatsApp groups cannot be read automatically. Students use the Manual Capture Inbox (`/inbox`) to paste announcements with explicit review before conversion.
