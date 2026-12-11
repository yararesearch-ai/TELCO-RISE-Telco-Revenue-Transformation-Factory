"""Tests for DRO decomposition, AssetStatePeriod MACD, and Hybrid Bridge checks."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.schemas import CheckStatus

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_dro_decomposition_and_hybrid_coexistence() -> None:
    assessment = assess_fulfillment_and_coexistence(
        EUROCONNECT_DIR,
        family_filter="Enterprise Connectivity",
    )

    plans_by_id = {p.scenario_id: p for p in assessment.decomposition_plans}
    scen2 = plans_by_id["EC-SCEN-002"]
    assert scen2.site_count == 10
    assert len(scen2.split_order_groups) == 10
    assert "Partial Fulfillment" in scen2.split_order_strategy

    tmf_apis = {s.tmf_api for s in scen2.steps}
    assert {"TMF645", "TMF641", "TMF637", "TMF678"}.issubset(tmf_apis)
    assert any(s.cfs_tag == "CFS_DDOS_MITIGATION" for s in scen2.steps)

    macd_ops = {m.macd_operation for m in assessment.macd_mappings}
    assert {
        "amend_bandwidth",
        "site_relocation",
        "renewal",
        "suspension_resume",
        "early_termination",
    } == macd_ops

    checks_by_id = {c.check_id: c for c in assessment.coexistence_checks}
    assert checks_by_id["COEX-01"].status == CheckStatus.WARNING
    assert "LegacyIsdnOrderSync" in checks_by_id["COEX-01"].rule
    assert checks_by_id["COEX-03"].status == CheckStatus.PASS


def test_orchestrate_cli_and_fulfillment_api(tmp_path: Path) -> None:
    out_file = tmp_path / "dro.json"
    res = runner.invoke(
        cli_app,
        [
            "orchestrate",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(out_file),
        ],
    )
    assert res.exit_code == 0
    assert "RISE Orchestrate" in res.stdout
    parsed = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(parsed["decomposition_plans"]) == 2

    api_res = client.get("/api/fulfillment", params={"family": "Enterprise Connectivity"})
    assert api_res.status_code == 200
    assert len(api_res.json()["coexistence_checks"]) == 5
