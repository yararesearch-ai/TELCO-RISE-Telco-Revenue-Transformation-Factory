"""Tests for `rise-mcp` domain MCP server tools."""

import asyncio
import json
from pathlib import Path

from telco_rise.mcp_server import mcp
from telco_rise.registry import MigrationRegistry


def test_mcp_server_lists_expected_tools() -> None:
    tools = asyncio.run(mcp.list_tools())
    names = {tool.name for tool in tools}
    assert names == {
        "discover_cpq_estate",
        "map_cpq_offers",
        "run_revenue_equivalence",
        "get_migration_status",
        "approve_migration_entity",
        "generate_architecture_blueprint",
        "generate_sfdmu_migration_bundle",
        "generate_dro_and_coexistence_plan",
        "reconcile_assets_and_billing",
        "list_revenue_innovation_packs",
        "build_digital_migration_twin_tool",
        "run_agent_workforce_tool",
        "evaluate_telecom_scenario_library_tool",
        "generate_customer_workshop_pack_tool",
        "consolidate_multi_org_estates_tool",
    }


def test_mcp_server_discover_map_approve_and_assure(tmp_path: Path) -> None:
    db_path = tmp_path / "mcp_reg.db"

    async def _run() -> None:
        disc_res = await mcp.call_tool(
            "discover_cpq_estate",
            {
                "source_dir": "synthetic-data/euroconnect",
                "family_filter": "Enterprise Connectivity",
            },
        )
        disc_text = disc_res.content[0].text
        disc_json = json.loads(disc_text)
        assert disc_json["family_filter"] == "Enterprise Connectivity"
        assert disc_json["summary"]["total_nodes"] > 0

        map_res = await mcp.call_tool(
            "map_cpq_offers",
            {
                "source_dir": "synthetic-data/euroconnect",
                "family_filter": "Enterprise Connectivity",
            },
        )
        map_json = json.loads(map_res.content[0].text)
        assert map_json["offers"][0]["sku"] == "EC-DIA-BASE"

        # Seed registry, approve QCP via MCP tool, then run equivalence reading registry DB
        from telco_rise.discovery import discover_estate

        MigrationRegistry(db_path).sync_from_graph(
            discover_estate(Path("synthetic-data/euroconnect"))
        )
        await mcp.call_tool(
            "approve_migration_entity",
            {"entity_id": "qcp:a0QEC0000001001", "actor": "mcp-reviewer", "db_path": str(db_path)},
        )

        status_res = await mcp.call_tool(
            "get_migration_status",
            {"db_path": str(db_path), "state": "approved"},
        )
        status_json = json.loads(status_res.content[0].text)
        assert any(item["source_id"] == "a0QEC0000001001" for item in status_json)

        assure_res = await mcp.call_tool(
            "run_revenue_equivalence",
            {"source_dir": "synthetic-data/euroconnect", "db_path": str(db_path)},
        )
        assure_json = json.loads(assure_res.content[0].text)
        assert all(o["report"]["status"] == "matched" for o in assure_json["outcomes"])

    asyncio.run(_run())
