"""Tests for FastAPI Control Tower backend endpoints and ROI calculator."""

from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from telco_rise.api.app import app

client = TestClient(app)


def test_api_health_discover_map_and_roi() -> None:
    assert client.get("/api/health").json()["status"] == "ok"

    disc = client.get("/api/discover", params={"family": "Enterprise Connectivity"})
    assert disc.status_code == 200
    assert disc.json()["family_filter"] == "Enterprise Connectivity"

    mapped = client.get("/api/map", params={"family": "Enterprise Connectivity"})
    assert mapped.status_code == 200
    assert mapped.json()["offers"][0]["sku"] == "EC-DIA-BASE"

    roi = client.post(
        "/api/roi/estimate",
        json={"scenario": "selective_transformation", "product_count": 400},
    )
    assert roi.status_code == 200
    body = roi.json()
    assert Decimal(body["estimated_investment_eur"]) == Decimal("1010000.00")
    assert len(body["assumptions"]) >= 3


def test_api_registry_sync_approve_and_assure_flow(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("RISE_REGISTRY_DB", str(tmp_path / "api_reg.db"))

    sync_res = client.post(
        "/api/registry/sync",
        json={"source_dir": "synthetic-data/euroconnect", "family": "Enterprise Connectivity"},
    )
    assert sync_res.status_code == 200
    assert any(r["entity_id"] == "qcp:a0QEC0000001001" for r in sync_res.json())

    base_assure = client.post("/api/assure", json={})
    assert base_assure.status_code == 200
    assert base_assure.json()["outcomes"][0]["report"]["status"] == "review_required"

    app_res = client.post(
        "/api/registry/approve",
        json={"entity_id": "qcp:a0QEC0000001001", "actor": "api-architect"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["state"] == "approved"

    after_assure = client.post("/api/assure", json={})
    assert after_assure.status_code == 200
    assert all(
        item["report"]["status"] == "matched"
        for item in after_assure.json()["outcomes"]
    )
