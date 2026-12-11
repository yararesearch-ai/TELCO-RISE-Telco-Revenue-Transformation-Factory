# Design - Spec 008: SFDMU PCM Data Plan Generator

## Modules
- `src/telco_rise/schemas/deployment.py`: `DeploymentStep`, `SfdmuDataPlan`, `DeployExecutionResult`.
- `src/telco_rise/deployment/sfdmu_planner.py`:
  - `generate_sfdmu_bundle(source_dir, output_dir, family_filter=None, db_path=None) -> SfdmuDataPlan`
  - `execute_sfdmu_bundle(bundle_dir, target_org=None, dry_run=True, db_path=None, runner=None) -> DeployExecutionResult`
- `src/telco_rise/cli/app.py`: `rise package` and `rise deploy`.
- `src/telco_rise/mcp_server.py`: `generate_sfdmu_bundle_tool`.
- `src/telco_rise/api/app.py`: `POST /api/deployment/bundle`.
- `apps/web/`: Adds `6. Migration Bundle` view showing generated CSV files, deployment sequence, gated approvals, and dry-run bundle generation.
