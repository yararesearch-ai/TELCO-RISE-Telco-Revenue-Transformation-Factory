# Design - Spec 009: DRO & Hybrid Bridge Coexistence

## Modules
- `src/telco_rise/schemas/fulfillment.py`: `FulfillmentStep`, `DroDecompositionPlan`, `MacdActionMapping`, `CoexistenceCheckItem`, `CoexistenceAssessment`.
- `src/telco_rise/fulfillment/orchestrator.py`:
  - `build_dro_decomposition(scenario, offers, integration_names)`
  - `build_macd_mappings()`
  - `assess_fulfillment_and_coexistence(source_dir, family_filter=None, scenarios_path=None) -> CoexistenceAssessment`
- `src/telco_rise/cli/app.py`: `rise orchestrate <source_dir> [--family] [--output] [--json]`.
- `src/telco_rise/mcp_server.py`: `generate_dro_and_coexistence_plan`.
- `src/telco_rise/api/app.py`: `GET /api/fulfillment`.
- `apps/web/`: Adds `7. DRO & Coexistence` view displaying site-split DRO steps, MACD mappings, and Hybrid Bridge coexistence checks.
