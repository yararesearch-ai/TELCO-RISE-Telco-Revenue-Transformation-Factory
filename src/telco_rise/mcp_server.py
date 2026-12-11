"""Thin `rise-mcp` domain server exposing TELCO RISE core services over MCP."""

import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from telco_rise.agents import run_agent_workforce
from telco_rise.architect import generate_target_architecture
from telco_rise.deployment import DEFAULT_BUNDLE_DIR, generate_sfdmu_bundle
from telco_rise.discovery import discover_estate
from telco_rise.equivalence import evaluate_telecom_scenario_library, run_assurance_suite
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.innovation import build_digital_migration_twin, list_innovation_packs
from telco_rise.mapping import build_mapping_plan, consolidate_multi_org_estates
from telco_rise.reconciliation import reconcile_contracts_and_billing
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.registry import MigrationState
from telco_rise.workshop import generate_customer_workshop_pack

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


@mcp.tool()
def generate_architecture_blueprint(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
) -> str:
    """Generate a TM Forum-aligned TargetArchitectureSpec JSON from a CPQ snapshot."""
    spec = generate_target_architecture(Path(source_dir), family_filter=family_filter)
    return spec.model_dump_json(indent=2)


@mcp.tool()
def generate_sfdmu_migration_bundle(
    source_dir: str = "synthetic-data/euroconnect",
    output_dir: str = str(DEFAULT_BUNDLE_DIR),
    family_filter: str | None = None,
    db_path: str | None = str(DEFAULT_REGISTRY_PATH),
) -> str:
    """Generate an ordered SFDMU PCM migration bundle and deployment runbook."""
    plan = generate_sfdmu_bundle(
        Path(source_dir),
        Path(output_dir),
        family_filter=family_filter,
        db_path=Path(db_path) if db_path else None,
    )
    return plan.model_dump_json(indent=2)


@mcp.tool()
def generate_dro_and_coexistence_plan(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
) -> str:
    """Generate DRO decomposition plans, AssetStatePeriod MACD, and Hybrid Bridge checks."""
    assessment = assess_fulfillment_and_coexistence(
        Path(source_dir),
        family_filter=family_filter,
    )
    return assessment.model_dump_json(indent=2)


@mcp.tool()
def reconcile_assets_and_billing(
    source_dir: str = "synthetic-data/euroconnect",
) -> str:
    """Reconcile CPQ contracts, assets, and billing schedules into migration cohorts."""
    report = reconcile_contracts_and_billing(Path(source_dir))
    return report.model_dump_json(indent=2)


@mcp.tool()
def list_revenue_innovation_packs() -> str:
    """List P2 Revenue Innovation Packs (Private 5G, SD-WAN/SASE, IoT Monetisation)."""
    packs = list_innovation_packs()
    return json.dumps([json.loads(p.model_dump_json()) for p in packs], indent=2)


@mcp.tool()
def build_digital_migration_twin_tool(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
    db_path: str | None = str(DEFAULT_REGISTRY_PATH),
) -> str:
    """Assemble the living Digital Migration Twin across all TELCO RISE studios."""
    twin_model = build_digital_migration_twin(
        Path(source_dir),
        family_filter=family_filter,
        db_path=Path(db_path) if db_path else None,
    )
    return twin_model.model_dump_json(indent=2)


@mcp.tool()
def run_agent_workforce_tool(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
    db_path: str | None = str(DEFAULT_REGISTRY_PATH),
    provider: str = "offline",
) -> str:
    """Run the LangGraph multi-agent Control Tower workforce with PII redaction."""
    report = run_agent_workforce(
        Path(source_dir),
        family_filter=family_filter,
        db_path=Path(db_path) if db_path else None,
        provider=provider,
    )
    return report.model_dump_json(indent=2)


@mcp.tool()
def evaluate_telecom_scenario_library_tool(
    source_dir: str = "synthetic-data/euroconnect",
    db_path: str | None = str(DEFAULT_REGISTRY_PATH),
) -> str:
    """Evaluate all 33 §7.2 Telecom Scenario Library checks."""
    report = evaluate_telecom_scenario_library(
        Path(source_dir),
        db_path=Path(db_path) if db_path else None,
    )
    return report.model_dump_json(indent=2)


@mcp.tool()
def generate_customer_workshop_pack_tool(
    source_dir: str = "synthetic-data/euroconnect",
    family_filter: str | None = None,
    db_path: str | None = str(DEFAULT_REGISTRY_PATH),
) -> str:
    """Generate the §12–§14 Customer Assessment Workshop & Demo Pack."""
    pack = generate_customer_workshop_pack(
        Path(source_dir),
        family_filter=family_filter,
        db_path=Path(db_path) if db_path else None,
    )
    return pack.model_dump_json(indent=2)


@mcp.tool()
def consolidate_multi_org_estates_tool(
    source_dirs: list[str] | None = None,
    family_filter: str | None = None,
) -> str:
    """Consolidate multiple CPQ/SFI org snapshots into Global TMF620 + Local Rate Overlays."""
    defaults = ["synthetic-data/euroconnect", "synthetic-data/sfi-enterprise"]
    dirs = [Path(p) for p in (source_dirs or defaults)]
    plan = consolidate_multi_org_estates(dirs, family_filter=family_filter)
    return plan.model_dump_json(indent=2)


def main() -> None:
    """Run `rise-mcp` over stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
