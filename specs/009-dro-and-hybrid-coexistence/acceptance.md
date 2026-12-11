# Acceptance Criteria - Spec 009

- [x] `EC-SCEN-002` (10-site DIA + DDoS) decomposes into ordered `TMF645` -> `TMF641` -> `TMF637` -> `TMF678` fulfillment steps and 10 site-level split-order groups supporting partial fulfillment.
- [x] MACD mappings cover bandwidth amendment, site relocation, renewal, suspension/resume, and early termination onto `Asset` / `AssetAction` / `AssetStatePeriod`.
- [x] Hybrid Bridge coexistence checks detect deprecated `EC-LEGACY-ISDN` / `LegacyIsdnOrderSync` cleanup warnings and verify billing sync (`MuleSoft_SAP_Billing_Sync`) and multi-site scaling.
- [x] `rise orchestrate`, `/api/fulfillment`, MCP tool, and SvelteKit UI pass `pytest`, `ruff`, `svelte-check`, and `vite build`.
