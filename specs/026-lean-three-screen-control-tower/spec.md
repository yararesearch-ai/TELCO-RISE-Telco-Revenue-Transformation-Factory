# Spec 026: Lean 3-Screen Action-First Control Tower (`/hallmark redesign`)

- **Status:** Completed (Verified 2026-12-14)
- **Target:** `apps/web/src/app.css`, `apps/web/src/lib/types.ts`, `apps/web/src/lib/DependencyFlow.svelte`, `apps/web/src/routes/+page.svelte`, `tests/test_playwright_ui.py`

## Architectural Shift (Option B)
Consolidate the 10-tab mostly read-only UI into a **Lean 3-Screen Control Tower + Bottom About View** focused on visual topology, human cutover governance, and executive ROI/readiness while leaving bulk CLI/GitOps tasks to `rise` CLI and `rise-mcp`:

1. **Workspace 1 - `1. Topology & Mapping` (`topology`):**
   - Sub-tabs: `Dependency Graph` (Svelte Flow + inspector), `Target Architecture` (platform + TMF APIs + ownership matrix), `SFI & Rate Ingest` (interactive SFI Core Runtime assessment via `GET /api/modernise/sfi-core`, Multi-Org Consolidation via `POST /api/consolidate`, and CSV Rate Card Ingestion via `POST /api/ingest/rates`).
2. **Workspace 2 - `2. Cutover Gate` (`cutover`):**
   - Sub-tabs: `Approvals & Equivalence` (Registry Sync, individual Approve, live Decimal equivalence & 33-scenario summary), `Billing & Bundle` (Contract reconciliation & rebuild SFDMU bundle via `POST /api/deployment/bundle`), `DRO & Agents` (pattern selector, coexistence checks, MACD map, LangGraph workforce & execution traces), `Org Connections` (tenant-scoped encrypted connection upsert/listing via `GET/POST /api/connections` with `X-Tenant-Id`).
3. **Workspace 3 - `3. Executive Case` (`executive`):**
   - Sub-tabs: `Business Case & Twin` (editable ROI calculator + Digital Twin readiness & blockers), `Workshop & Packs` (Customer Assessment Workshop Pack & 8 Innovation Packs).
4. **Bottom View - `About TELCO RISE` (`about`):**
   - Zero-scroll overview at `1280x720` (`scrollHeight <= clientHeight`) explaining the project + hub-and-spoke SVG + 7 migration paths.

## Hallmark Floor & App Screen Standards
- Keep all colors and status indicators in CSS custom properties (`app.css`), removing hex literals from `DependencyFlow.svelte` and palette color strings from `+page.svelte` (Gate 48).
- Add Hallmark CSS stamp, `overflow-x: clip` on `html`/`body`, `prefers-reduced-motion: reduce`, `:focus-visible`, tabular numerals, flat single-level containers (no nested cards inside cards, Gate 4), sentence-case labels (no tracked uppercase, Gate 67), and remove middle-dot joined meta strings (Gate 63).
- Persist active view and sub-tab in URL query params (`?view=...&tab=...`) and provide source-estate + tenant (`X-Tenant-Id`) switching in the top bar.
- Strictly zero em dashes (`U+2014`) across all files.
