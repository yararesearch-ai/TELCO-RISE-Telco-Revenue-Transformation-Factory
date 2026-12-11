# Acceptance Criteria - Spec 006

- [x] FastAPI endpoints (`/api/health`, `/api/discover`, `/api/map`, `/api/assure`, `/api/registry`, `/api/registry/sync`, `/api/registry/approve`, `/api/roi/estimate`) pass automated `TestClient` tests.
- [x] `RoiEstimate` uses `Decimal` arithmetic and clearly lists editable assumptions + confidence level.
- [x] Approving `qcp:a0QEC0000001001` via `/api/registry/approve` causes `/api/assure` to flip `EC-SCEN-001` to `matched`.
- [x] `apps/web/` passes `svelte-check` (`0 errors, 0 warnings`) and builds cleanly (`vite build` + `@sveltejs/adapter-static`) with `@xyflow/svelte` dependency graph, ROI calculator, registry approval controls, and equivalence table.
