# Spec 024: Multi-Tenant Isolation, Encrypted Credentials, Dual-Workspace UI & Compatibility Matrix

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Cross-Cutting Hardening in `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Harden TELCO RISE for multi-customer delivery and executive demos via tenant-scoped persistence, Fernet-encrypted OAuth/org credential metadata storage, `rise doctor` environment diagnostics, a Business (`Executive`) vs. `Engineering` UI mode toggle + Execution Logs viewer, and `SECURITY.md` / `docs/COMPATIBILITY_MATRIX.md`.

## 2. Deliverables
1. **Encrypted Tenant Credential Store (`src/telco_rise/connectors/credentials.py`):**
   - `TenantConnectionStore` persisting tenant-scoped Salesforce OAuth/Connected App configs encrypted at rest using `cryptography.fernet.Fernet` derived from `RISE_CREDENTIAL_KEY` / explicit secret without storing plaintext tokens.
2. **Tenant Isolation in Migration Registry (`src/telco_rise/schemas/registry.py`, `src/telco_rise/registry/store.py`):**
   - Add `tenant_id` (default `"default"`) across `registry_entities` and `registry_audit_log`, isolating sync, list, approve, and status queries per customer tenant.
3. **Environment Diagnostics (`rise doctor` CLI) + Tenant API routes (`X-Tenant-Id` / `/api/connections`).**
4. **SvelteKit UI (`apps/web/src/routes/+page.svelte`):**
   - Header workspace switcher (`All`, `Executive`, `Engineering`) filtering studio views cleanly for business vs. technical audiences, plus Live Execution Logs table in View `10. Agent Workforce`.
5. **Governance & Release Docs:** `SECURITY.md` and `docs/COMPATIBILITY_MATRIX.md`.
6. **Tests (`tests/test_sfi_core_and_tenant_security.py`).**
