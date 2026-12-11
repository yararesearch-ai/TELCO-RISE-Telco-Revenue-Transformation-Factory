# Spec 025: Bottom About & Migration Paths Infographic View

- **Status:** Completed (Verified 2026-12-11)
- **Scope:** Control Tower UI (`apps/web/src/routes/+page.svelte`) + Playwright E2E check (`tests/test_playwright_ui.py`)

## Requirements
1. Add one bottom-anchored navigation menu item (`About TELCO RISE`) at the foot of the Control Tower sidebar (and in the mobile drawer), always visible regardless of workspace filter mode (`All`, `Executive`, `Engineering`).
2. Render a zero-scroll overview page at `1280x720` desktop resolution (`scrollHeight <= clientHeight`) containing:
   - Concise description of what TELCO RISE is (open, deterministic Salesforce CPQ / Vlocity / BSS to Core Revenue Cloud transformation factory).
   - An inline SVG hub-and-spoke infographic illustrating Source Estates -> Canonical Core (`EstateGraph` + `TelcoOfferIR` + `Decimal`) -> Target Revenue Cloud & TM Forum outputs.
   - A compact balanced grid detailing all 7 supported telco migration paths plus core platform guarantees.
3. Verify zero JavaScript errors, zero em dashes (`U+2014`), clean `svelte-check` / `vite build`, and zero vertical overflow at `1280x720` in Playwright.
