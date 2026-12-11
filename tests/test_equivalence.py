"""Tests for Decimal-exact Revenue Equivalence Engine and `rise assure` CLI."""

import json
from decimal import Decimal
from pathlib import Path

from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.equivalence import run_assurance_suite
from telco_rise.schemas import EquivalenceStatus

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_assurance_detects_unapproved_qcp_delta_and_matches_when_approved() -> None:
    baseline = run_assurance_suite(EUROCONNECT_DIR)
    by_id = {o.scenario_id: o for o in baseline.outcomes}

    # EC-SCEN-001 has 15km distance -> EuroConnectQCP adds (15 - 10) * 85 = 425.00 NRC
    scen1 = by_id["EC-SCEN-001"]
    assert scen1.source_snapshot.total_nrc == Decimal("1925.00")
    assert scen1.target_snapshot.total_nrc == Decimal("1500.00")
    assert scen1.report.nrc_delta == Decimal("-425.00")
    assert scen1.report.tcv_delta == Decimal("-425.00")
    assert scen1.report.status == EquivalenceStatus.REVIEW_REQUIRED
    assert scen1.report.line_diffs[0].sku == "EC-NRC-INSTALL"

    # EC-SCEN-002 has 8km distance and 36m waiver -> matches deterministically
    scen2 = by_id["EC-SCEN-002"]
    assert scen2.source_snapshot.total_nrc == Decimal("0.00")
    assert scen2.report.tcv_delta == Decimal("0.00")
    assert scen2.report.status == EquivalenceStatus.MATCHED

    # Once EuroConnectQCP proposal is approved in Target RC, both scenarios match 0.00
    approved = run_assurance_suite(
        EUROCONNECT_DIR,
        approved_proposal_ids={"a0QEC0000001001"},
    )
    for outcome in approved.outcomes:
        assert outcome.report.status == EquivalenceStatus.MATCHED
        assert outcome.report.mrc_delta == Decimal("0.00")
        assert outcome.report.nrc_delta == Decimal("0.00")
        assert outcome.report.tcv_delta == Decimal("0.00")


def test_rise_assure_cli_baseline_and_applied_proposals(tmp_path: Path) -> None:
    out_file = tmp_path / "assurance.json"
    res = runner.invoke(
        app,
        ["assure", str(EUROCONNECT_DIR), "--apply-proposals", "--output", str(out_file)],
    )
    assert res.exit_code == 0
    assert "RISE Assure" in res.stdout
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["approved_proposal_ids"] == ["a0QEC0000001001"]
    assert all(item["report"]["status"] == "matched" for item in data["outcomes"])
