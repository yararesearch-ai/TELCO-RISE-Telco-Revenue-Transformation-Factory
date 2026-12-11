# Design - Spec 006: FastAPI Backend & SvelteKit Control Tower

## Backend API (`src/telco_rise/api/`)
- `roi.py`: Editable `RoiInput` and `RoiEstimate` (`Decimal`-exact) supporting `minimal_migration`, `selective_transformation`, and `business_reinvention` scenarios (§4.2 of Blueprint), returning editable assumptions and confidence levels (never guaranteed savings).
- `app.py`: FastAPI application (`rise-api`) serving:
  - `GET /api/health`
  - `GET /api/discover` (`source_dir`, `family`)
  - `GET /api/map` (`source_dir`, `family`)
  - `POST /api/assure` (`source_dir`, `approved_proposal_ids`, `use_registry`)
  - `GET /api/registry` (`state`)
  - `POST /api/registry/sync` (`source_dir`, `family`)
  - `POST /api/registry/approve` (`entity_id`, `actor`, `comment`)
  - `POST /api/roi/estimate` (`RoiInput`)
- `apps/api/main.py`: Thin Blueprint entrypoint importing `app` from `telco_rise.api.app`.

## Unified Frontend (`apps/web/`)
- SvelteKit + Vite + Tailwind CSS v4 + `@xyflow/svelte` (`SvelteFlow`, `Controls`, `Background`).
- Single-app unified Control Tower with 4 views (`Overview & ROI`, `Dependency Graph`, `Control Plane & Approvals`, `Revenue Equivalence`), proxying `/api/*` to `http://127.0.0.1:8000` in dev (`vite.config.ts`) and configurable via `PUBLIC_API_BASE`.
