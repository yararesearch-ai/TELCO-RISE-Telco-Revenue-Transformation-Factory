"""Tests for Decimal-exact Asset, Contract & Billing Reconciliation."""

import json
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.reconciliation import reconcile_contracts_and_billing
from telco_rise.schemas import AssetDisposition, ReconciliationStatus

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_reconcile_contracts_and_billing_dispositions() -> None:
    report = reconcile_contracts_and_billing(EUROCONNECT_DIR)

    assert report.total_contracts == 4
    assert report.active_migrate_count == 1
    assert report.renewal_cohort_count == 1
    assert report.archive_only_count == 1
    assert report.variance_count == 1
    assert report.total_variance_mrc == Decimal("-60.00")

    by_id = {item.contract_id: item for item in report.items}
    assert by_id["CTR-EC-2026-01"].disposition == AssetDisposition.MIGRATE_ACTIVE_ASSET
    assert by_id["CTR-EC-2025-09"].disposition == AssetDisposition.MIGRATE_ON_RENEWAL
    assert by_id["CTR-EC-2021-04"].disposition == AssetDisposition.ARCHIVE_ONLY
    assert by_id["CTR-EC-2026-07"].disposition == AssetDisposition.RECONCILIATION_HOLD
    assert by_id["CTR-EC-2026-07"].status == ReconciliationStatus.VARIANCE_DETECTED
    assert by_id["CTR-EC-2026-07"].variance_mrc == Decimal("-60.00")


def test_reconcile_cli_and_api_endpoint(tmp_path: Path) -> None:
    out_file = tmp_path / "recon.json"
    res = runner.invoke(
        cli_app,
        ["reconcile", str(EUROCONNECT_DIR), "--output", str(out_file)],
    )
    assert res.exit_code == 0
    assert "RISE Reconcile" in res.stdout
    parsed = json.loads(out_file.read_text(encoding="utf-8"))
    assert parsed["variance_count"] == 1

    api_res = client.get("/api/reconciliation")
    assert api_res.status_code == 200
    assert Decimal(api_res.json()["total_variance_mrc"]) == Decimal("-60.00")
