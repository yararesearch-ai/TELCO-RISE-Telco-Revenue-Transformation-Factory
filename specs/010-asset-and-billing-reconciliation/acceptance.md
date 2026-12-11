# Acceptance Criteria - Spec 010

- [x] Expired/legacy `EC-LEGACY-ISDN` contract is classified `archive_only` (excluded from active Revenue Cloud load).
- [x] Near-renewal contract is classified `migrate_on_renewal` under Pattern 5.
- [x] Contract with CPQ vs. Billing MRC variance (`-60.00`) is flagged `variance_detected` and `reconciliation_hold` using `Decimal`.
- [x] `rise reconcile`, `/api/reconciliation`, MCP tool, and SvelteKit UI pass `pytest`, `ruff`, `svelte-check`, and `vite build`.
