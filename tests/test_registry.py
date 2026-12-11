"""Tests for Migration Registry persistence, approvals, and CLI integration."""

from decimal import Decimal
from pathlib import Path

from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.discovery import discover_estate
from telco_rise.mapping import build_mapping_plan
from telco_rise.registry import MigrationRegistry
from telco_rise.schemas import EquivalenceStatus, MigrationState

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_registry_sync_approve_and_preserve_state(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    registry = MigrationRegistry(db_path)

    graph = discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")
    plan = build_mapping_plan(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")
    registry.sync_from_graph(graph)
    registry.sync_from_mapping(plan)

    records = {r.entity_id: r for r in registry.list_records()}
    assert records["product:EC-DIA-BASE"].state == MigrationState.MAPPED
    assert records["qcp:a0QEC0000001001"].state == MigrationState.AWAITING_APPROVAL

    approved = registry.approve("a0QEC0000001001", actor="telco-architect", comment="QCP verified")
    assert approved.state == MigrationState.APPROVED
    assert approved.approved_by == "telco-architect"
    assert "a0QEC0000001001" in registry.approved_proposal_ids()

    # Re-syncing discovery/mapping must preserve existing human approval
    registry.sync_from_graph(graph)
    registry.sync_from_mapping(plan)
    refreshed = {r.entity_id: r for r in registry.list_records()}
    assert refreshed["qcp:a0QEC0000001001"].state == MigrationState.APPROVED

    audit = registry.get_audit_log("qcp:a0QEC0000001001")
    assert len(audit) == 2
    assert audit[-1].to_state == MigrationState.APPROVED


def test_cli_sync_approve_status_and_assure_with_db(tmp_path: Path) -> None:
    db_path = tmp_path / "cli_reg.db"
    out_assure = tmp_path / "assure.json"

    res_sync = runner.invoke(
        app,
        ["sync", str(EUROCONNECT_DIR), "--family", "Enterprise Connectivity", "--db", str(db_path)],
    )
    assert res_sync.exit_code == 0

    res_status = runner.invoke(
        app,
        ["status", "--state", "awaiting_approval", "--db", str(db_path), "--json"],
    )
    assert res_status.exit_code == 0
    assert "EuroConnectQCP" in res_status.stdout

    res_approve = runner.invoke(
        app,
        ["approve", "qcp:a0QEC0000001001", "--by", "cfo-team", "--db", str(db_path)],
    )
    assert res_approve.exit_code == 0

    res_assure = runner.invoke(
        app,
        ["assure", str(EUROCONNECT_DIR), "--db", str(db_path), "--output", str(out_assure)],
    )
    assert res_assure.exit_code == 0
    payload = out_assure.read_text(encoding="utf-8")
    assert EquivalenceStatus.MATCHED.value in payload
    assert str(Decimal("0.00")) in payload
