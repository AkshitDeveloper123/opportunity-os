# Security & Privacy Architecture (`docs/SECURITY.md`)

## Implemented Security Controls
1. **Password Hashing**: Passwords use **Argon2id** (`argon2-cffi`, memory cost 64 MiB, time cost 2, parallelism 2).
2. **Cookie Sessions & CSRF Defense**:
   - Session tokens are HMAC-SHA256 signed with expiry (`SESSION_TTL_HOURS`) and stored exclusively in `HttpOnly`, `SameSite=Lax` cookies (`opportunityos_session`)—never `localStorage`.
   - Unsafe HTTP methods (`POST`, `PUT`, `PATCH`, `DELETE`) carrying the session cookie validate `Origin` / `Referer` headers against `CORS_ORIGINS` and `FRONTEND_URL`.
3. **Strict Server-Side Scoping & RBAC**:
   - All student queries and mutations scope to `current_user.id` server-side.
   - Admin routes (`/api/v1/admin/*`, `/api/v1/sources/sync`, `/api/v1/sources/runs`) require `require_admin` (`user.role == "admin"`).
4. **SSRF Protection (`validate_public_http_url`)**:
   - User-submitted opportunity URLs, capture URLs, and learning resource links restrict schemes to `http`/`https` and reject loopback, private RFC1918, link-local (`169.254.0.0/16`), cloud metadata hosts, and embedded credentials.
5. **AI Guardrails & Secret Redaction**:
   - The AI assistant exposes **zero** raw SQL, shell, or filesystem tools; only narrowly scoped user-authorized Python functions run.
   - All model outputs are parsed through strict Pydantic schemas (`AssistantStructuredOutput`).
   - State-mutating tool actions create pending `action_approvals` rows requiring explicit user approval.
   - Structured JSON logs and `agent_runs` redact `Bearer`, OpenAI (`sk-...`), Gemini (`AIza...`), Brabble (`brbl_...`), and password patterns.
6. **Rate Limiting**: `slowapi` rate-limits `/auth/register`, `/auth/login`, and `/assistant/chat`.

## Threat Model Summary
| Threat | Mitigation |
| :--- | :--- |
| Credential theft via XSS / token exfiltration | `HttpOnly` signed cookies; no tokens in `localStorage`; React auto-escaping. |
| Cross-Site Request Forgery (CSRF) | `SameSite=Lax` cookie + backend `Origin`/`Referer` allowlist guard on unsafe methods. |
| Horizontal Privilege Escalation (IDOR) | Every service lookup filters `Model.user_id == current_user.id`. |
| Vertical Privilege Escalation | `require_admin` checks `role == "admin"` server-side; UI hiding is secondary. |
| Server-Side Request Forgery (SSRF) | `validate_public_http_url` blocks private/loopback/link-local/metadata destinations. |
| Prompt Injection / Arbitrary Tool Abuse | Fixed Python tool functions scoped to `current_user`, pattern blocking on SQL/shell requests, mandatory user approval before writes. |
| Secret Leakage | `.env` ignored by Git; redaction filter in structured logger and `agent_runs`. |

## Production Launch & Privacy Caveats
- **Demo Seed Credentials Warning**: Seeded accounts (`student@opportunityos.local`, `admin@opportunityos.local`) and default `SESSION_SECRET` in `.env.example` are strictly for local development. Before any production deployment:
  1. Generate a high-entropy `SESSION_SECRET`.
  2. Set `SESSION_COOKIE_SECURE=true` behind HTTPS/TLS termination.
  3. Disable/remove demo seed accounts or rotate passwords immediately.
  4. Use PostgreSQL (not SQLite) with automated encrypted backups.
- **Compliance Notice**: Security controls in code do not constitute formal legal certification (such as DPDP Act, GDPR, or SOC 2 compliance). Perform institutional privacy review, add a privacy notice, and configure data retention/export/deletion workflows before onboarding real student cohorts.
