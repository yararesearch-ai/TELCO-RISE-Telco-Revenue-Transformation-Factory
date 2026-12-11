"""Tests for Spec 020 (CSV Rate Card Ingest) & Spec 021 (Multi-Org Federation)."""

import asyncio
import json
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from lxml import etree
from typer.testing import CliRunner

from telco_rise.api.app import app as api_app
from telco_rise.cli.app import app as cli_app
from telco_rise.equivalence import run_assurance_suite
from telco_rise.mapping import consolidate_multi_org_estates, ingest_rate_card_csv
from telco_rise.mcp_server import mcp
from telco_rise.metadata_gen import generate_rlm_metadata_package
from telco_rise.schemas import EquivalenceStatus

RATE_CSV = Path("synthetic-data/fiberco-rates/rate_card.csv")
EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
SFI_DIR = Path("synthetic-data/sfi-enterprise")
runner = CliRunner()
client = TestClient(api_app)


def test_ingest_rate_card_csv_metadata_equivalence_and_cli(tmp_path: Path) -> None:
    snap_dir = tmp_path / "fiber_snap"
    res = ingest_rate_card_csv(csv_path=RATE_CSV, output_dir=snap_dir, sku="FIBER-REG-DIA")
    assert res.row_count == 5
    assert res.matched_fields == ["Site_Zone", "Bandwidth_Mbps", "Term_Months"]
    assert res.mapping_plan.offers[0].sku == "FIBER-REG-DIA"
    assert len(res.mapping_plan.attribute_definitions) == 3

    meta = generate_rlm_metadata_package(
        snap_dir,
        tmp_path / "rlm_pkg",
        family_filter="Fiber & Wholesale",
    )
    assert len(meta.decision_matrices) == 1
    dm_root = etree.parse(meta.decision_matrices[0]).getroot()
    assert dm_root.tag.endswith("DecisionMatrixDefinition")

    # Verify equivalence uses matrix_rows including Carrier_Tail_Markup
    eq = run_assurance_suite(snap_dir)
    assert len(eq.outcomes) == 3
    assert all(o.report.status == EquivalenceStatus.MATCHED for o in eq.outcomes)
    assert eq.outcomes[2].source_snapshot.total_mrc == Decimal("1340.00")

    cli_out = tmp_path / "cli_snap"
    cli_res = runner.invoke(
        cli_app,
        [
            "ingest-rates",
            str(RATE_CSV),
            "--sku",
            "FIBER-CLI",
            "--output-dir",
            str(cli_out),
            "--json",
        ],
    )
    assert cli_res.exit_code == 0
    assert json.loads(cli_res.stdout)["offer_sku"] == "FIBER-CLI"

    api_res = client.post(
        "/api/ingest/rates",
        json={
            "csv_text": RATE_CSV.read_text(encoding="utf-8"),
            "sku": "FIBER-API",
            "output_dir": str(tmp_path / "api_snap"),
        },
    )
    assert api_res.status_code == 200
    assert api_res.json()["offer_sku"] == "FIBER-API"


def test_multi_org_federation_consolidation_cli_api_and_mcp(tmp_path: Path) -> None:
    plan = consolidate_multi_org_estates([EUROCONNECT_DIR, SFI_DIR])
    assert plan.source_orgs == ["euroconnect", "sfi-enterprise"]
    assert plan.global_master_count >= 2
    assert plan.duplicate_clusters_count >= 1
    all_skus = {sku for c in plan.duplicate_clusters for sku in c.overlapping_skus}
    assert "euroconnect:EC-SDWAN-BASE" in all_skus
    assert "sfi-enterprise:SFI-SDWAN-OFFER" in all_skus
    assert "euroconnect:EC-LEGACY-ISDN" in plan.retired_candidates
    assert "sfi-enterprise:SFI-LEGACY-MPLS-2G" in plan.retired_candidates

    out_json = tmp_path / "fed.json"
    res = runner.invoke(
        cli_app,
        ["consolidate", str(EUROCONNECT_DIR), str(SFI_DIR), "--output", str(out_json), "--json"],
    )
    assert res.exit_code == 0
    assert json.loads(res.stdout)["duplicate_clusters_count"] >= 1

    api_res = client.post(
        "/api/consolidate",
        json={"source_dirs": [str(EUROCONNECT_DIR), str(SFI_DIR)]},
    )
    assert api_res.status_code == 200
    assert api_res.json()["global_master_count"] >= 2

    async def _call_mcp() -> dict:
        out = await mcp.call_tool(
            "consolidate_multi_org_estates_tool",
            {"source_dirs": [str(EUROCONNECT_DIR), str(SFI_DIR)]},
        )
        return json.loads(out.content[0].text)

    assert asyncio.run(_call_mcp())["duplicate_clusters_count"] >= 1
