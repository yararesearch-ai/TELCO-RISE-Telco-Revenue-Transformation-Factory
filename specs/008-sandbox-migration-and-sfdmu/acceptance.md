# Acceptance Criteria - Spec 008

- [x] `generate_sfdmu_bundle` writes valid SFDMU `export.json` + 5 ordered CSV files + `deploy-manifest.json` + `DEPLOY_RUNBOOK.md` for `Enterprise Connectivity`.
- [x] Unapproved `human_guided_proposal` items in `MigrationRegistry` appear in `gated_approvals` and clear once approved.
- [x] `execute_sfdmu_bundle(..., dry_run=True)` validates bundle integrity without requiring `sf`; mocked live execution invokes `sf sfdmu run` and transitions mapped products to `migrated` in `MigrationRegistry`.
- [x] `rise package`, `rise deploy`, `/api/deployment/bundle`, MCP tool, and SvelteKit UI pass all checks (`pytest`, `ruff`, `svelte-check`, `vite build`).
