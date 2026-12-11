# Spec 008: Sandbox Migration & SFDMU PCM Data Plan Generator

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `§6.10` (DevOps, Sandbox Data Migration & SFDMU Plans)

## Goal
Generate repeatable, ordered Revenue Cloud Product Catalog Management (PCM) migration bundles from `RevenueCloudMappingPlan` (`rise map`) aligned with `SalesforceLabs/revenue-cloud-foundations` (`datasets/qb-pcm`):
- Produces SFDMU `export.json` + deterministic CSVs (`AttributeDefinition.csv`, `ProductSellingModel.csv`, `Product2.csv`, `ProductRelatedComponent.csv`, `PricebookEntry.csv`).
- Produces a deployment & rollback manifest (`deploy-manifest.json`, `DEPLOY_RUNBOOK.md`) checking org feature prerequisites and gating on unapproved `human_guided_proposal` items in `MigrationRegistry`.
- Provides `rise package` and `rise deploy --dry-run` (plus `--org <alias>` for live `sf sfdmu run` execution), `rise-mcp` tool, FastAPI `/api/deployment/bundle`, and Control Tower UI panel.

## Non-Goals
- Deploying custom Apex/Flow metadata packages (handled separately via `sf project deploy`).
