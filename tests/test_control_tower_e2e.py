"""End-to-end integration test exercising the Control Tower UI bundle and all studio APIs."""

from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from telco_rise.api.app import app

client = TestClient(app)


def test_control_tower_full_nine_studio_journey(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("RISE_REGISTRY_DB", str(tmp_path / "e2e.db"))

    # 1. Static Control Tower UI served at `/` (when built)
    if Path("apps/web/build/index.html").exists():
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert "TELCO RISE" in root_res.text

    # 2. Studio 1 (Discover) & Studio 4 (Map)
    disc = client.get("/api/discover", params={"family": "Enterprise Connectivity"})
    assert disc.status_code == 200
    assert disc.json()["summary"]["total_nodes"] > 0

    mapped = client.get("/api/map", params={"family": "Enterprise Connectivity"})
    assert mapped.status_code == 200
    assert mapped.json()["offers"][0]["sku"] == "EC-DIA-BASE"

    # 3. Studio 2 (ROI)
    roi = client.post("/api/roi/estimate", json={"scenario": "business_reinvention"})
    assert roi.status_code == 200
    assert Decimal(roi.json()["annual_operational_savings_eur"]) > Decimal("0")

    # 4. Sync Registry -> Check Baseline Twin & Equivalence -> Approve QCP -> Re-Verify
    sync = client.post(
        "/api/registry/sync",
        json={"family": "Enterprise Connectivity"},
    )
    assert sync.status_code == 200

    twin_before = client.get("/api/twin", params={"family": "Enterprise Connectivity"}).json()
    assert twin_before["equivalence_matched_count"] == 1

    approve = client.post(
        "/api/registry/approve",
        json={"entity_id": "qcp:a0QEC0000001001", "actor": "e2e-architect"},
    )
    assert approve.status_code == 200
    assert approve.json()["state"] == "approved"

    assure = client.post("/api/assure", json={"use_registry": True})
    assert assure.status_code == 200
    assert all(o["report"]["status"] == "matched" for o in assure.json()["outcomes"])

    twin_after = client.get("/api/twin", params={"family": "Enterprise Connectivity"}).json()
    assert twin_after["equivalence_matched_count"] == 2
    assert twin_after["readiness_score_pct"] > twin_before["readiness_score_pct"]

    # 5. Studio 3 (Architect), SFDMU Bundle, DRO & Coexistence, Reconciliation, Innovation
    arch = client.get("/api/architect", params={"family": "Enterprise Connectivity"})
    assert arch.status_code == 200
    assert len(arch.json()["tmf_mappings"]) >= 9

    bundle = client.post(
        "/api/deployment/bundle",
        json={"family": "Enterprise Connectivity", "output_dir": str(tmp_path / "bundle")},
    )
    assert bundle.status_code == 200
    assert bundle.json()["csv_files"]["Product2.csv"] == 6

    dro = client.get("/api/fulfillment", params={"family": "Enterprise Connectivity"})
    assert dro.status_code == 200
    assert len(dro.json()["coexistence_checks"]) == 5

    recon = client.get("/api/reconciliation")
    assert recon.status_code == 200
    assert recon.json()["variance_count"] == 1

    packs = client.get("/api/innovation/packs")
    assert packs.status_code == 200
    assert len(packs.json()) == 8
