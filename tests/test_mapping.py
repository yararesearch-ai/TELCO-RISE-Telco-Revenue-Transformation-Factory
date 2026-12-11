"""Tests for CPQ -> TelcoOfferIR -> Revenue Cloud PCM mapping."""

import json
from decimal import Decimal
from pathlib import Path

from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.discovery import load_estate_snapshot
from telco_rise.mapping import build_mapping_plan, map_cpq_to_ir
from telco_rise.schemas import AutomationTier, CommercialRole

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_map_cpq_to_ir_enterprise_connectivity() -> None:
    snapshot = load_estate_snapshot(EUROCONNECT_DIR)
    offers = map_cpq_to_ir(snapshot, family_filter="Enterprise Connectivity")

    assert len(offers) == 1
    dia = offers[0]
    assert dia.sku == "EC-DIA-BASE"
    assert dia.commercial_role == CommercialRole.BASE_CONNECTIVITY
    assert dia.selling_models[0].base_price == Decimal("1200.00")

    child_skus = {c.component_sku for c in dia.child_components}
    assert child_skus == {
        "EC-CPE-RTR",
        "EC-SEC-DDOS",
        "EC-NET-STATICIP",
        "EC-SLA-GOLD",
        "EC-NRC-INSTALL",
    }
    assert "EC-LEGACY-ISDN" not in child_skus

    tiers_by_id = {r.rule_id: r.automation_tier for r in dia.pricing_rules}
    assert tiers_by_id["a0REC0000001001"] == AutomationTier.AUTO_DETERMINISTIC
    assert tiers_by_id["a0DEC0000001001"] == AutomationTier.AUTO_DETERMINISTIC
    assert tiers_by_id["a0QEC0000001001"] == AutomationTier.HUMAN_GUIDED_PROPOSAL
    assert tiers_by_id["01pEC0000001001"] == AutomationTier.HUMAN_GUIDED_PROPOSAL


def test_build_mapping_plan_and_cli(tmp_path: Path) -> None:
    plan = build_mapping_plan(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")
    assert len(plan.pcm_products) == 6
    assert {a.code for a in plan.attribute_definitions} == {
        "Bandwidth_Mbps__c",
        "Region_Zone__c",
        "Site_Distance_Km__c",
    }
    assert {r.rule_id for r in plan.human_review_items} == {
        "a0QEC0000001001",
        "01pEC0000001001",
    }

    out_file = tmp_path / "map.json"
    result = runner.invoke(
        app,
        [
            "map",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(out_file),
        ],
    )
    assert result.exit_code == 0
    assert "RISE Map" in result.stdout
    parsed = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(parsed["offers"]) == 1
