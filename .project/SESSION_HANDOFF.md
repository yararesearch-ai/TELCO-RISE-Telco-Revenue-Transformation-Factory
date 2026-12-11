# Session Handoff

## Latest Completed Milestone
- Completed all remaining P0 foundation specs (**Specs 004, 005, and 006**):
  - **Spec 004:** SQLite-backed `MigrationRegistry` (`rise sync`, `rise status`, `rise approve`, plus `--db` integration in `rise assure`).
  - **Spec 005:** `rise-mcp` (`mcp.server.mcpserver.MCPServer`) exposing 5 domain tools + 4 product `skills/` (`revenue-cloud`, `telecom`, `migration`, `assurance`).
  - **Spec 006:** FastAPI Control Tower API (`rise-api`, `apps/api/main.py`) with editable `Decimal` ROI calculator + SvelteKit + Tailwind + `@xyflow/svelte` UI (`apps/web/`).

## Next Phase (P1 / Specs 007+)
Pick the next expansion capability from `.project/BACKLOG.md`:
1. **Spec 007 — Target Architecture & TM Forum API Generator (`F-101`):** Generate `TMF620`–`TMF679` mappings and sequence diagrams (`RISE Architect`).
2. **Spec 008 — Sandbox Deployment & SFDMU Data Plans (`§6.10`):** Wire `SalesforceLabs/revenue-cloud-foundations` PCM data plans + `sf` deploy pipelines against a live RLM org.
3. **Spec 009 — Order Decomposition / DRO & Hybrid Bridge Coexistence (`F-102`, `F-103`).**

## Run Locally
```bash
uv run rise-api                                # Backend API on :8000
npm --prefix apps/web run dev                  # SvelteKit Control Tower on :5173
```
