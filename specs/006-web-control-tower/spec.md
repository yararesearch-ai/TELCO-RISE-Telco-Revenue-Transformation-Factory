# Spec 006: FastAPI Backend & Unified SvelteKit Control Tower

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-012`

## Goal
1. Expose `discovery`, `mapping`, `equivalence`, `registry`, and editable `ROI Business Case` endpoints via FastAPI (`src/telco_rise/api/` + `apps/api/main.py` + `rise-api` script).
2. Build the unified SvelteKit + Tailwind + Svelte Flow (`@xyflow/svelte`) Control Tower (`apps/web/`) combining:
   - **Business Value Studio:** Editable ROI scenario calculator (§4.2) with transparent assumptions & confidence levels.
   - **Estate Dependency Graph:** Interactive `@xyflow/svelte` visualization colored by migration disposition.
   - **Migration Control Plane:** Live registry state table + one-click human approval for `awaiting_approval` QCP/Apex rules.
   - **Assurance Studio:** Revenue Equivalence comparison (`Source CPQ` vs. `Target Revenue Cloud`) reflecting registry approvals in real time.

## Non-Goals
- Multi-tenant authentication / SSO (single-workspace P0 demo & local control tower).
- Live Salesforce deployment execution button (deferred to P1 orchestrator).
