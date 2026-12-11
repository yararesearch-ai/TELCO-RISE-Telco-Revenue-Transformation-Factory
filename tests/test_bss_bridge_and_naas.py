"""Tests for Spec 022 (Full TMF620-679 BSS Bridge) & Spec 023 (NaaS/CAMARA & Agentforce)."""

import json
from decimal import Decimal
from pathlib import Path

from typer.testing import CliRunner

from telco_rise.architect import generate_bss_bridge_contracts
from telco_rise.cli.app import app as cli_app
from telco_rise.discovery import load_estate_snapshot
from telco_rise.equivalence import evaluate_quote_snapshot
from telco_rise.innovation import get_innovation_pack
from telco_rise.schemas import QuoteEngine, QuoteScenario, ScenarioLine, SellingModelType

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_full_tmf_bss_bridge_contracts_and_cli(tmp_path: Path) -> None:
    bridge_dir = tmp_path / "bss_bridge"
    summary = generate_bss_bridge_contracts("EuroConnect Telecom", bridge_dir)
    assert len(summary.covered_tmf_apis) == 12
    assert Path(summary.split_horizon_guard_path).exists()

    openapi = json.loads(Path(summary.openapi_path).read_text(encoding="utf-8"))
    assert len(openapi["paths"]) == 12
    assert "/tmf-api/productCatalogManagement/v4/productOffering" in openapi["paths"]
    assert "/tmf-api/usageManagement/v4/usage" in openapi["paths"]

    raml_text = Path(summary.raml_path).read_text(encoding="utf-8")
    assert "#%RAML 1.0" in raml_text
    assert "TMF635" in raml_text

    cli_bridge = tmp_path / "cli_bridge"
    res = runner.invoke(
        cli_app,
        ["architect", str(EUROCONNECT_DIR), "--bridge-dir", str(cli_bridge)],
    )
    assert res.exit_code == 0
    assert "12 TM Forum APIs" in res.stdout
    assert (cli_bridge / "mulesoft" / "split-horizon-guard.json").exists()


def test_naas_camara_pack_usage_overage_decimal_and_agentforce() -> None:
    naas = get_innovation_pack("naas-camara")
    assert naas.sample_offer.selling_models[0].model_type == SellingModelType.USAGE_POOLED
    assert "TMF635" in naas.tm_forum_apis

    actions_file = Path("migration-packs/agentic-sales-ops/agentforce-actions.json")
    actions_doc = json.loads(actions_file.read_text(encoding="utf-8"))
    topics = {t["topic_name"] for t in actions_doc["agentforce_topics"]}
    assert topics == {
        "GuidedConnectivityQuote",
        "ProactiveRenewalCoTerm",
        "DealDeskPricingException",
    }

    snap = load_estate_snapshot(EUROCONNECT_DIR)
    scen = QuoteScenario(
        scenario_id="NAAS-USAGE-01",
        name="5G CAMARA Boost Burst Pool",
        customer_segment="Enterprise",
        currency="EUR",
        term_months=12,
        site_count=1,
        lines=[
            ScenarioLine(
                sku="EC-DIA-BASE",
                quantity=Decimal("1"),
                selected_attributes={"Bandwidth_Mbps__c": "1000", "Region_Zone__c": "DE-Metro"},
                usage_units=Decimal("150"),
                included_pool_units=Decimal("100"),
                overage_unit_rate=Decimal("2.50"),
            )
        ],
    )
    calc = evaluate_quote_snapshot(QuoteEngine.SOURCE_CPQ, scen, snap)
    # 1200.00 base + (50 * 2.50 = 125.00 overage) = 1325.00 MRC
    assert calc.total_mrc == Decimal("1325.00")
    assert "NaaS / IoT Pooled Usage Overage Rating" in calc.line_breakdown[0].applied_rules
