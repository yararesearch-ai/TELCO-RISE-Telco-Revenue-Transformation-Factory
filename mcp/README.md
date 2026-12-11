# `rise-mcp` — TELCO RISE Domain MCP Server

Thin Model Context Protocol (`stdio`) facade over `telco_rise` core Python services (`src/telco_rise/mcp_server.py`).

## Exposed Tools
- `discover_cpq_estate(source_dir, family_filter)`
- `map_cpq_offers(source_dir, family_filter)`
- `run_revenue_equivalence(source_dir, approved_ids, db_path)`
- `get_migration_status(db_path, state)`
- `approve_migration_entity(entity_id, actor, comment, db_path)`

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
