# Spec 016: Live Dual-Org Equivalence Runner & Playwright Browser E2E

- **Status:** Completed (Verified 2026-12-11)
- **Goal:**
  1. Add a live dual-org quote equivalence runner (`src/telco_rise/equivalence/live_runner.py`, `rise assure --source-org ... --target-org ...`) calling Source CPQ (`SBQQ.ServiceRouter` / Apex REST) and Target Revenue Cloud Sales Transaction API (`/services/data/v62.0/connect/rev/sales-transaction/actions/place`).
  2. Add an `Agents` view to the SvelteKit Control Tower and a real headless Chromium Playwright E2E test (`tests/test_playwright_ui.py`).
