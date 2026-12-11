"""Tests for P2 Revenue Innovation Packs and Digital Migration Twin."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.discovery import discover_estate
from telco_rise.innovation import (
    build_digital_migration_twin,
    get_innovation_pack,
    list_innovation_packs,
    render_twin_markdown,
)
from telco_rise.registry import MigrationRegistry
from telco_rise.schemas import SellingModelType

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()
client = TestClient(api_app)


def test_innovation_packs_validate_and_cover_p2_models() -> None:
    packs = list_innovation_packs()
    assert {p.pack_id for p in packs} == {
        "agentic-sales-ops",
        "fiber-wholesale",
        "iot",
        "naas-camara",
        "partner-digital-commerce",
        "private-5g",
        "sdwan",
        "sfi-managed-to-core",
    }

    iot = get_innovation_pack("iot")
    assert iot.sample_offer.selling_models[0].model_type == SellingModelType.USAGE_POOLED
    assert "TMF635" in iot.tm_forum_apis

    p5g = get_innovation_pack("private-5g")
    assert p5g.sample_offer.sku == "EC-P5G-CAMPUS"


def test_digital_migration_twin_reflects_registry_approvals(tmp_path: Path) -> None:
    db_path = tmp_path / "twin.db"
    reg = MigrationRegistry(db_path)
    reg.sync_from_graph(discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity"))

    twin_before = build_digital_migration_twin(
        EUROCONNECT_DIR,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )
    assert twin_before.equivalence_matched_count == 1
    assert twin_before.equivalence_scenarios_total == 2
    assert twin_before.variance_contracts_count == 1
    assert len(twin_before.signoff_blockers) >= 2

    reg.approve("a0QEC0000001001", actor="twin-reviewer")
    twin_after = build_digital_migration_twin(
        EUROCONNECT_DIR,
        family_filter="Enterprise Connectivity",
        db_path=db_path,
    )
    assert twin_after.equivalence_matched_count == 2
    assert twin_after.readiness_score_pct > twin_before.readiness_score_pct

    md = render_twin_markdown(twin_after)
    assert "# Digital Migration Twin" in md


def test_innovate_and_twin_cli_and_api(tmp_path: Path) -> None:
    res_inn = runner.invoke(cli_app, ["innovate"])
    assert res_inn.exit_code == 0
    assert "Private 5G" in res_inn.stdout

    out_json = tmp_path / "twin.json"
    out_md = tmp_path / "twin.md"
    res_twin = runner.invoke(
        cli_app,
        [
            "twin",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(out_json),
            "--report",
            str(out_md),
        ],
    )
    assert res_twin.exit_code == 0
    assert "Digital Migration Twin" in res_twin.stdout
    assert json.loads(out_json.read_text(encoding="utf-8"))["mapped_offers_count"] == 1
    assert "Cutover Readiness Score" in out_md.read_text(encoding="utf-8")

    packs_api = client.get("/api/innovation/packs")
    assert packs_api.status_code == 200
    assert len(packs_api.json()) == 8

    twin_api = client.get("/api/twin", params={"family": "Enterprise Connectivity"})
    assert twin_api.status_code == 200
    assert twin_api.json()["readiness_score_pct"] > 0
