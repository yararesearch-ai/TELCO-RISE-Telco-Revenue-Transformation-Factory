"""Tests for Spec 019 (SFI Managed -> Core Runtime) & Spec 024 (Tenant Isolation & Security)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.connectors import TenantConnectionStore
from telco_rise.discovery import discover_estate, load_estate_snapshot
from telco_rise.modernisation import assess_sfi_managed_to_core_runtime
from telco_rise.registry import MigrationRegistry

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
SFI_DIR = Path("synthetic-data/sfi-enterprise")
runner = CliRunner()
client = TestClient(api_app)


def test_sfi_managed_to_core_runtime_cli_and_api() -> None:
    snap = load_estate_snapshot(SFI_DIR)
    report = assess_sfi_managed_to_core_runtime(snap)
    assert report.managed_catalog_count >= 1
    assert report.total_omnistudio_components == 3
    assert report.active_components_to_migrate == 2
    assert report.retire_candidates_count == 1
    assert "StandardOmniStudioRuntime" in " ".join(report.prerequisite_checks)

    res_cli = runner.invoke(cli_app, ["modernize-sfi", str(SFI_DIR), "--json"])
    assert res_cli.exit_code == 0
    assert json.loads(res_cli.stdout)["active_components_to_migrate"] == 2

    res_api = client.get("/api/modernise/sfi-core", params={"source_dir": str(SFI_DIR)})
    assert res_api.status_code == 200
    assert res_api.json()["retire_candidates_count"] == 1


def test_tenant_registry_and_encrypted_connection_isolation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "tenant_reg.db"
    graph = discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")

    reg_a = MigrationRegistry(db_path, tenant_id="operator-alpha")
    reg_b = MigrationRegistry(db_path, tenant_id="operator-beta")
    reg_a.sync_from_graph(graph)
    reg_b.sync_from_graph(graph)

    reg_a.approve("qcp:a0QEC0000001001", actor="alpha-architect")
    assert "a0QEC0000001001" in reg_a.approved_proposal_ids()
    assert "a0QEC0000001001" not in reg_b.approved_proposal_ids()

    conn_file = tmp_path / "connections.json"
    store = TenantConnectionStore(conn_file, master_key="test-key-seed")
    summary = store.upsert_connection(
        tenant_id="operator-alpha",
        alias="cpq-sbx",
        login_url="https://test.salesforce.com",
        username="admin@alpha.example",
        secret="SUPER_SECRET_OAUTH_TOKEN_XYZ",
    )
    assert summary.has_secret is True
    raw_disk = conn_file.read_text(encoding="utf-8")
    assert "SUPER_SECRET_OAUTH_TOKEN_XYZ" not in raw_disk
    assert store.decrypt_secret("operator-alpha", "cpq-sbx") == "SUPER_SECRET_OAUTH_TOKEN_XYZ"
    assert store.list_connections("operator-beta") == []

    with pytest.raises(KeyError):
        store.decrypt_secret("operator-beta", "cpq-sbx")

    # API X-Tenant-Id isolation
    monkeypatch.setenv("RISE_REGISTRY_DB", str(db_path))
    monkeypatch.setenv("RISE_CONNECTIONS_FILE", str(conn_file))
    monkeypatch.setenv("RISE_CREDENTIAL_KEY", "test-key-seed")

    conns_a = client.get("/api/connections", headers={"X-Tenant-Id": "operator-alpha"})
    assert conns_a.status_code == 200
    assert len(conns_a.json()) == 1
    assert "SUPER_SECRET_OAUTH_TOKEN_XYZ" not in conns_a.text

    conns_b = client.get("/api/connections", headers={"X-Tenant-Id": "operator-beta"})
    assert conns_b.status_code == 200
    assert conns_b.json() == []


def test_rise_doctor_cli() -> None:
    res = runner.invoke(cli_app, ["doctor", "--json"])
    assert res.exit_code == 0
    payload = json.loads(res.stdout)
    assert "python_version" in payload
    assert payload["upstream_foundations_pinned_sha"] is not None
