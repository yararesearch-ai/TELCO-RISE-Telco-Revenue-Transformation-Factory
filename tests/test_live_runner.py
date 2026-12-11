"""Tests for live dual-org quote equivalence runner and `rise assure --source-org`."""

import json
import subprocess
from decimal import Decimal
from pathlib import Path

from telco_rise.equivalence import (
    LiveDualOrgRunner,
    build_cpq_quote_payload,
    build_rlm_sales_transaction_payload,
    load_canonical_scenarios,
)
from telco_rise.schemas import EquivalenceStatus

SCENARIOS = load_canonical_scenarios(Path("synthetic-data/euroconnect/canonical_quotes.json"))


def test_payload_builders_and_live_dual_org_runner_matched() -> None:
    scen = SCENARIOS[0]
    cpq_payload = build_cpq_quote_payload(scen)
    rlm_payload = build_rlm_sales_transaction_payload(scen)

    assert cpq_payload["scenarioId"] == "EC-SCEN-001"
    assert rlm_payload["graph"]["graphId"] == "EC-SCEN-001"

    def fake_sf(args: list[str]) -> subprocess.CompletedProcess[str]:
        endpoint = args[4]
        if "cpq-quote-eval" in endpoint:
            body = {
                "totalMrc": "1530.00",
                "totalNrc": "1925.00",
                "lines": [{"sku": "EC-DIA-BASE", "mrc": "1200.00", "nrc": "0.00"}],
            }
        else:
            body = {
                "totalMrc": "1530.00",
                "totalNrc": "1925.00",
                "lines": [{"sku": "EC-DIA-BASE", "mrc": "1200.00", "nrc": "0.00"}],
            }
        return subprocess.CompletedProcess(
            args=args, returncode=0, stdout=json.dumps(body), stderr=""
        )

    outcome = LiveDualOrgRunner(runner=fake_sf).evaluate_live_scenario(
        scen,
        source_org="cpq-sbx",
        target_org="rlm-sbx",
    )
    assert outcome.report.status == EquivalenceStatus.MATCHED
    assert outcome.report.tcv_delta == Decimal("0.00")


def test_live_dual_org_runner_detects_mismatch() -> None:
    scen = SCENARIOS[0]

    def fake_sf_mismatch(args: list[str]) -> subprocess.CompletedProcess[str]:
        endpoint = args[4]
        if "cpq-quote-eval" in endpoint:
            body = {"totalMrc": "1530.00", "totalNrc": "1925.00", "lines": []}
        else:
            body = {"totalMrc": "1530.00", "totalNrc": "1500.00", "lines": []}
        return subprocess.CompletedProcess(
            args=args, returncode=0, stdout=json.dumps(body), stderr=""
        )

    outcome = LiveDualOrgRunner(runner=fake_sf_mismatch).evaluate_live_scenario(
        scen,
        source_org="cpq-sbx",
        target_org="rlm-sbx",
    )
    assert outcome.report.status == EquivalenceStatus.MISMATCH
    assert outcome.report.nrc_delta == Decimal("-425.00")
