# `rise-mcp` - TELCO RISE Domain MCP Server

Thin Model Context Protocol (`stdio`) facade over `telco_rise` core Python services (`src/telco_rise/mcp_server.py`).

## Exposed Tools
- `discover_cpq_estate(source_dir, family_filter)`
- `map_cpq_offers(source_dir, family_filter)`
- `run_revenue_equivalence(source_dir, approved_ids, db_path)`
- `get_migration_status(db_path, state)`
- `approve_migration_entity(entity_id, actor, comment, db_path)`
- `generate_architecture_blueprint(source_dir, family_filter)`
- `generate_sfdmu_migration_bundle(source_dir, output_dir, family_filter, db_path)`
- `generate_dro_and_coexistence_plan(source_dir, family_filter)`
- `reconcile_assets_and_billing(source_dir)`
- `list_revenue_innovation_packs()`
- `build_digital_migration_twin_tool(source_dir, family_filter, db_path)`
- `run_agent_workforce_tool(source_dir, family_filter, db_path, provider)`
- `evaluate_telecom_scenario_library_tool(source_dir, db_path)`
- `generate_customer_workshop_pack_tool(source_dir, family_filter, db_path)`
- `consolidate_multi_org_estates_tool(source_dirs, family_filter)`

## Client Configuration Example (Antigravity / Claude Code / Cursor)

```json
{
  "mcpServers": {
    "telco-rise": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/TELCO-RISE-Telco-Revenue-Transformation-Factory", "rise-mcp"]
    }
  }
}
```
