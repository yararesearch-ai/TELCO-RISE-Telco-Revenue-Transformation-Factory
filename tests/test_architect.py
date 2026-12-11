"""Tests for RISE Architect TM Forum & Target Architecture generator."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.architect import (
    generate_architecture_from_snapshot,
    generate_target_architecture,
    render_architecture_markdown,
)
from telco_rise.cli.app import app as cli_app
from telco_rise.discovery.loader import EstateSnapshot

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_generate_target_architecture_euroconnect() -> None:
    spec = generate_target_architecture(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")

    assert "Core Salesforce Revenue Cloud" in spec.recommended_platform
    tmf_by_id = {m.tmf_id: m for m in spec.tmf_mappings}
    assert set(tmf_by_id) >= {
        "TMF620",
        "TMF622",
        "TMF637",
        "TMF641",
        "TMF645",
        "TMF648",
        "TMF651",
        "TMF678",
        "TMF679",
    }
    assert "OSS_Network_Feasibility_Check" in tmf_by_id["TMF645"].source_entities
    assert "MuleSoft_SAP_Billing_Sync" in tmf_by_id["TMF678"].source_entities
    assert "flowchart TB" in spec.mermaid_architecture
    assert "sequenceDiagram" in spec.mermaid_sequence

    md = render_architecture_markdown(spec)
    assert "# RISE Architect" in md
    assert "Hybrid Bridge Data Ownership Matrix" in md


def test_detects_vlocity_coexistence_gate() -> None:
    snap = EstateSnapshot(
        estate_name="Legacy Vlocity Org",
        products=[{"Id": "01t1", "ProductCode": "VLOCITY-FIBER", "Name": "Vlocity Fiber"}],
        features=[],
        options=[],
        product_rules=[],
        price_rules=[],
        lookup_queries=[],
        discount_schedules=[],
        qcp_scripts=[],
        apex_classes=[],
        flows=[],
        integrations=[],
    )
    spec = generate_architecture_from_snapshot(snap)
    assert "Communications Cloud" in spec.recommended_platform


def test_architect_cli_and_api_endpoint(tmp_path: Path) -> None:
    out_json = tmp_path / "arch.json"
    out_md = tmp_path / "arch.md"
    res = runner.invoke(
        cli_app,
        [
            "architect",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(out_json),
            "--report",
            str(out_md),
        ],
    )
    assert res.exit_code == 0
    assert "RISE Architect" in res.stdout
    assert json.loads(out_json.read_text(encoding="utf-8"))["tmf_mappings"]
    assert "TMF645" in out_md.read_text(encoding="utf-8")

    api_res = client.get("/api/architect", params={"family": "Enterprise Connectivity"})
    assert api_res.status_code == 200
    assert api_res.json()["rollout_pattern"].startswith("Hybrid Bridge")
