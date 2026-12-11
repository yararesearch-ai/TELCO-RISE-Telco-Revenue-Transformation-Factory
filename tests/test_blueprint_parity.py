"""Tests for Spec 017 complete Blueprint parity across all studios and open assets."""

import asyncio
import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.discovery import discover_estate, load_estate_snapshot
from telco_rise.discovery.code_analyzer import (
    classify_code_modernisation,
    generate_reporting_migration_plan,
    run_salesforce_code_analyzer,
)
from telco_rise.mcp_server import mcp
from telco_rise.schemas import NodeKind

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_deep_discovery_modernisation_and_reporting_plan() -> None:
    graph = discover_estate(EUROCONNECT_DIR)
    kinds = {n.kind for n in graph.nodes}
    assert {
        NodeKind.LWC,
        NodeKind.VISUALFORCE,
        NodeKind.BILLING_SCHEDULE,
        NodeKind.REPORT,
        NodeKind.DASHBOARD,
        NodeKind.PERMISSION_SET,
    }.issubset(kinds)

    snapshot = load_estate_snapshot(EUROCONNECT_DIR)
    known_skus = {p["ProductCode"] for p in snapshot.products}
    recs = classify_code_modernisation(snapshot, known_skus)
    actions = {r.action for r in recs}
    assert "Replace with Standard Revenue Cloud" in actions
    assert "Replace with LWC" in actions
    assert "Retire" in actions

    rep_items = generate_reporting_migration_plan(snapshot)
    assert len(rep_items) >= 3

    scan = run_salesforce_code_analyzer(Path("src/telco_rise"), known_skus=known_skus)
    assert scan["engine"] in ("sf_code_analyzer", "telco_rise_deterministic_ast_fallback")


def test_telecom_scenario_library_cli_api_and_mcp(tmp_path: Path) -> None:
    out_json = tmp_path / "library.json"
    res = runner.invoke(
        cli_app,
        ["assure", str(EUROCONNECT_DIR), "--library", "--output", str(out_json)],
    )
    assert res.exit_code == 0
    assert "33/33" in res.stdout or "/33 verified" in res.stdout
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["total_scenarios"] == 33
    assert parsed["counts_by_category"] == {
        "commercial": 9,
        "operational": 8,
        "financial": 8,
        "technical": 8,
    }

    api_res = client.get("/api/assurance/library")
    assert api_res.status_code == 200
    assert api_res.json()["total_scenarios"] == 33

    async def _call_mcp() -> dict:
        out = await mcp.call_tool(
            "evaluate_telecom_scenario_library_tool",
            {"source_dir": str(EUROCONNECT_DIR)},
        )
        return json.loads(out.content[0].text)

    assert asyncio.run(_call_mcp())["total_scenarios"] == 33


def test_migration_patterns_and_customer_workshop_pack(tmp_path: Path) -> None:
    res_orch = runner.invoke(
        cli_app,
        ["orchestrate", str(EUROCONNECT_DIR), "--pattern", "renewal_led", "--json"],
    )
    assert res_orch.exit_code == 0
    assert "Pattern 5" in json.loads(res_orch.stdout)["rollout_pattern"]

    api_dro = client.get("/api/fulfillment", params={"pattern": "new_business_first"})
    assert api_dro.status_code == 200
    assert "Pattern 1" in api_dro.json()["rollout_pattern"]

    ws_json = tmp_path / "workshop.json"
    ws_md = tmp_path / "workshop.md"
    res_ws = runner.invoke(
        cli_app,
        [
            "workshop",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(ws_json),
            "--report",
            str(ws_md),
        ],
    )
    assert res_ws.exit_code == 0
    pack = json.loads(ws_json.read_text(encoding="utf-8"))
    assert len(pack["demo_moments"]) == 6
    assert len(pack["mvp_scorecard"]) == 8
    assert len(pack["practice_offerings"]) == 4
    assert len(pack["land_and_expand_phases"]) == 5
    assert "# TELCO RISE Customer Assessment Workshop Pack" in ws_md.read_text(encoding="utf-8")

    api_ws = client.get("/api/workshop", params={"family": "Enterprise Connectivity"})
    assert api_ws.status_code == 200
    assert len(api_ws.json()["demo_moments"]) == 6
