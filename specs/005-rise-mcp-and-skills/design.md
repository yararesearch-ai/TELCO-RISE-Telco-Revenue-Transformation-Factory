# Design — Spec 005: `rise-mcp` & Product Skills

## MCP Domain Server (`src/telco_rise/mcp_server.py`)
Uses `mcp.server.mcpserver.MCPServer("telco-rise")` exposed as the `rise-mcp` console script (`stdio` transport by default):
- `discover_cpq_estate(source_dir, family_filter)` -> `discover_estate` JSON
- `map_cpq_offers(source_dir, family_filter)` -> `build_mapping_plan` JSON
- `run_revenue_equivalence(source_dir, approved_ids, db_path)` -> `run_assurance_suite` JSON
- `get_migration_status(db_path, state)` -> `MigrationRegistry.list_records` JSON
- `approve_migration_entity(entity_id, actor, comment, db_path)` -> `MigrationRegistry.approve` JSON

## Product Skills (`skills/`)
Strictly separated from `.agents/` (dev workflow):
- `skills/revenue-cloud/SKILL.md`: Revenue Cloud PCM, Selling Models, Pricing Procedures, Context Service, Foundations reuse.
- `skills/telecom/SKILL.md`: TM Forum SID (`Product Offering <-> CFS <-> RFS`), Open APIs (`TMF620`–`TMF679`), On-Net/Off-Net pricing, multi-site scale.
- `skills/migration/SKILL.md`: CPQ -> `TelcoOfferIR` -> RLM workflow using `rise` CLI / `rise-mcp` and `ADR-004` approval gates.
- `skills/assurance/SKILL.md`: `Decimal`-exact Revenue Equivalence triage and sign-off protocol.
