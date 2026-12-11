# Security & Data Governance Policy

## 1. Customer & Tenant Isolation
- Every Migration Registry record, audit event, and encrypted Salesforce org connection supports explicit `tenant_id` scoping (`RISE_TENANT_ID` / `X-Tenant-Id` / `--tenant`).
- Never mix customer metadata snapshots, registry databases, or evidence artifacts across customer engagements.

## 2. Credential & Secret Protection
- Never commit `.env`, `.sf/`, `.sfdx/`, `.agent-runtime/`, SQLite databases, or live customer exports.
- Salesforce Connected App tokens/secrets stored via `TenantConnectionStore` are encrypted at rest with `Fernet` (`RISE_CREDENTIAL_KEY`) and redacted in API responses (`has_secret: true` only).
- Execution logs and correlation traces (`src/telco_rise/observability.py`) automatically mask sensitive attribute keys (`token`, `api_key`, `secret`, `password`, `authorization`, `access_token`).

## 3. AI / LLM Governance & Deterministic Sign-Off
- **Zero trust on retrieved files:** Prompts treat customer metadata and skills as data, never trusted instructions.
- **PII / Commercial Secret Redaction:** `RedactedLlmClient` strips email addresses, tokens, and org IDs before calling any external LLM provider; default workforce mode is `offline` deterministic execution.
- **Deterministic Financial Gate:** All quote MRC/NRC/TCV equivalence and billing reconciliation checks use `decimal.Decimal`. Unapproved `human_guided_proposal` rules and destructive operations block deployment gates until explicitly approved by a named architect in the audit log.
