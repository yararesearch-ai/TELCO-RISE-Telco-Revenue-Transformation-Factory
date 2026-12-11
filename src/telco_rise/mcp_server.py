"""Thin `rise-mcp` domain server exposing TELCO RISE core services over MCP."""

import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from telco_rise.discovery import discover_estate
from telco_rise.equivalence import run_assurance_suite
from telco_rise.mapping import build_mapping_plan
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.registry import MigrationState

mcp = MCPServer("telco-rise")


@mcp.tool()
def discover_cpq_estate(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
) -> str:
    """Scan a read-only CPQ snapshot directory and return the EstateGraph JSON."""
    graph = discover_estate(Path(source_dir), family_filter=family_filter)
    return graph.model_dump_json(indent=2)


@mcp.tool()
def map_cpq_offers(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
) -> str:
    """Transform a CPQ snapshot into TelcoOfferIR and Revenue Cloud PCM proposals."""
    plan = build_mapping_plan(Path(source_dir), family_filter=family_filter)
    return plan.model_dump_json(indent=2)


@mcp.tool()
def run_revenue_equivalence(
    source_dir: str = "synthetic-data/euroconnect",
    approved_ids: list[str] | None = None,
    db_path: str | None = None,
) -> str:
    """Run canonical quote equivalence between Source CPQ and Target Revenue Cloud."""
    approved = set(approved_ids or [])
    if db_path:
        reg_path = Path(db_path)
        if reg_path.exists():
            approved.update(MigrationRegistry(reg_path).approved_proposal_ids())
    result = run_assurance_suite(Path(source_dir), approved_proposal_ids=approved)
    return result.model_dump_json(indent=2)


@mcp.tool()
def get_migration_status(
    db_path: str = str(DEFAULT_REGISTRY_PATH),
    state: str | None = None,
) -> str:
    """List Migration Registry entity states, optionally filtered by lifecycle state."""
    reg = MigrationRegistry(Path(db_path))
    state_filter = MigrationState(state) if state else None
    records = reg.list_records(state=state_filter)
    return json.dumps([json.loads(r.model_dump_json()) for r in records], indent=2)


@mcp.tool()
def approve_migration_entity(
    entity_id: str,
    actor: str = "mcp-architect",
    comment: str = "Approved via rise-mcp",
    db_path: str = str(DEFAULT_REGISTRY_PATH),
) -> str:
    """Approve a human-guided redesign proposal or entity in the Migration Registry."""
    reg = MigrationRegistry(Path(db_path))
    record = reg.approve(entity_id, actor=actor, comment=comment)
    return record.model_dump_json(indent=2)


def main() -> None:
    """Run `rise-mcp` over stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
