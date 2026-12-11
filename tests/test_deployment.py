"""Tests for SFDMU PCM migration bundle generator and sandbox deployment runner."""

import csv
import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.deployment import SFDMUError, execute_sfdmu_bundle, generate_sfdmu_bundle
from telco_rise.discovery import discover_estate
from telco_rise.registry import MigrationRegistry
from telco_rise.schemas import MigrationState

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_generate_sfdmu_bundle_writes_ordered_csvs_and_gates_unapproved(tmp_path: Path) -> None:
    db_path = tmp_path / "reg.db"
    reg = MigrationRegistry(db_path)
    reg.sync_from_graph(discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity"))

    bundle_dir = tmp_path / "bundle"
    plan = generate_sfdmu_bundle(
        EUROCONNECT_DIR,
        bundle_dir,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )

    assert plan.csv_files["Product2.csv"] == 6
    assert plan.csv_files["ProductRelatedComponent.csv"] == 5
    assert plan.csv_files["AttributeDefinition.csv"] == 3
    assert (bundle_dir / "export.json").exists()
    assert (bundle_dir / "DEPLOY_RUNBOOK.md").exists()
    assert any("a0QEC0000001001" in item for item in plan.gated_approvals)

    with (bundle_dir / "Product2.csv").open("r", encoding="utf-8") as f:
        skus = {row["ProductCode"] for row in csv.DictReader(f)}
    assert "EC-DIA-BASE" in skus
    assert "EC-LEGACY-ISDN" not in skus
    assert "EC-SDWAN-BASE" not in skus

    # Approve QCP -> gated list shrinks
    reg.approve("a0QEC0000001001", actor="architect")
    plan2 = generate_sfdmu_bundle(
        EUROCONNECT_DIR,
        bundle_dir,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )
    assert not any("a0QEC0000001001" in item for item in plan2.gated_approvals)


def test_execute_sfdmu_bundle_dry_run_and_mocked_live_deploy(tmp_path: Path) -> None:
    db_path = tmp_path / "reg.db"
    reg = MigrationRegistry(db_path)
    reg.sync_from_graph(discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity"))

    bundle_dir = tmp_path / "bundle"
    generate_sfdmu_bundle(
        EUROCONNECT_DIR,
        bundle_dir,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )

    dry = execute_sfdmu_bundle(bundle_dir, dry_run=True, db_path=db_path)
    assert dry.status == "dry_run_validated"
    assert "Product2.csv" in dry.validated_files

    with pytest.raises(SFDMUError, match="--org"):
        execute_sfdmu_bundle(bundle_dir, dry_run=False)

    def fake_sfdmu(args: list[str]) -> subprocess.CompletedProcess[str]:
        assert args[:3] == ["sf", "sfdmu", "run"]
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="OK", stderr="")

    live = execute_sfdmu_bundle(
        bundle_dir,
        target_org="rlm-sbx",
        dry_run=False,
        db_path=db_path,
        runner=fake_sfdmu,
    )
    assert live.status == "deployed"
    assert "product:EC-DIA-BASE" in live.migrated_entity_ids

    recs = {r.entity_id: r for r in reg.list_records()}
    assert recs["product:EC-DIA-BASE"].state == MigrationState.MIGRATED


def test_package_deploy_cli_and_api_bundle(tmp_path: Path) -> None:
    bundle_dir = tmp_path / "cli_bundle"
    res_pkg = runner.invoke(
        cli_app,
        [
            "package",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output-dir",
            str(bundle_dir),
        ],
    )
    assert res_pkg.exit_code == 0
    assert "RISE Package" in res_pkg.stdout

    res_dep = runner.invoke(cli_app, ["deploy", str(bundle_dir)])
    assert res_dep.exit_code == 0
    assert "dry_run_validated" in res_dep.stdout

    api_res = client.post(
        "/api/deployment/bundle",
        json={"family": "Enterprise Connectivity", "output_dir": str(tmp_path / "api_bundle")},
    )
    assert api_res.status_code == 200
    body = json.loads(api_res.text)
    assert body["csv_files"]["Product2.csv"] == 6
