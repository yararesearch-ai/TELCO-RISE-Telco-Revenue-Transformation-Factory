"""Tests for Spec 018: SFI / Vlocity CME -> Core Revenue Cloud (RLM + DRO)."""

import json
import subprocess
from pathlib import Path

from lxml import etree
from typer.testing import CliRunner

from telco_rise.cli.app import app as cli_app
from telco_rise.connectors import SfiExtractor, write_snapshot_dir
from telco_rise.discovery import discover_estate, load_estate_snapshot
from telco_rise.discovery.code_analyzer import classify_code_modernisation
from telco_rise.discovery.omnistudio_analyzer import analyze_omnistudio_components
from telco_rise.equivalence import (
    LiveDualOrgRunner,
    build_sfi_cart_payload,
    load_canonical_scenarios,
    run_assurance_suite,
)
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.mapping import build_mapping_plan, map_sfi_to_ir
from telco_rise.metadata_gen import generate_rlm_metadata_package
from telco_rise.schemas import EquivalenceStatus, NodeKind

SFI_DIR = Path("synthetic-data/sfi-enterprise")
runner = CliRunner()


def test_sfi_discovery_mapping_and_metadata_generation(tmp_path: Path) -> None:
    graph = discover_estate(SFI_DIR, family_filter="SFI Enterprise Connectivity")
    kinds = {n.kind for n in graph.nodes}
    assert {NodeKind.PRODUCT, NodeKind.PRODUCT_RULE, NodeKind.LOOKUP_QUERY, NodeKind.FLOW}.issubset(
        kinds
    )

    snapshot = load_estate_snapshot(SFI_DIR)
    offers = map_sfi_to_ir(snapshot, family_filter="SFI Enterprise Connectivity")
    assert len(offers) == 1
    offer = offers[0]
    assert offer.sku == "SFI-SDWAN-OFFER"
    assert len(offer.child_components) == 4
    assert len(offer.attributes) == 3
    assert len(offer.constraint_rules) == 2

    plan = build_mapping_plan(SFI_DIR, family_filter="SFI Enterprise Connectivity")
    assert plan.offers[0].sku == "SFI-SDWAN-OFFER"
    assert len(plan.human_review_items) >= 2

    meta = generate_rlm_metadata_package(
        SFI_DIR,
        tmp_path,
        family_filter="SFI Enterprise Connectivity",
    )
    assert len(meta.expression_sets) == 1
    assert len(meta.decision_matrices) == 1
    dm_root = etree.parse(meta.decision_matrices[0]).getroot()
    assert dm_root.tag.endswith("DecisionMatrixDefinition")


def test_sfi_om_to_dro_and_omnistudio_modernisation() -> None:
    snapshot = load_estate_snapshot(SFI_DIR)
    omni_recs = analyze_omnistudio_components(snapshot)
    assert len(omni_recs) == 3
    actions = {r.action for r in omni_recs}
    assert actions == {"Replace with LWC", "Reimplement via Revenue Cloud APIs", "Retire"}

    all_recs = classify_code_modernisation(snapshot, {"SFI-SDWAN-OFFER"})
    assert len(all_recs) == 3

    coexistence = assess_fulfillment_and_coexistence(
        SFI_DIR,
        family_filter="SFI Enterprise Connectivity",
    )
    assert len(coexistence.decomposition_plans) == 2
    first_plan = coexistence.decomposition_plans[0]
    assert "SFI -> DRO" in first_plan.split_order_strategy
    assert any(s.tmf_api == "TMF645" for s in first_plan.steps)
    assert any(s.tmf_api == "TMF637" for s in first_plan.steps)


def test_sfi_equivalence_live_cart_adapter_and_cli(tmp_path: Path) -> None:
    assurance = run_assurance_suite(SFI_DIR)
    assert len(assurance.outcomes) == 2
    assert assurance.outcomes[0].report.status == EquivalenceStatus.MATCHED
    assert "SFI CalculationMatrix" in " ".join(
        assurance.outcomes[0].source_snapshot.line_breakdown[0].applied_rules
    )

    scenarios = load_canonical_scenarios(SFI_DIR / "canonical_quotes.json")
    cart_payload = build_sfi_cart_payload(scenarios[0])
    assert cart_payload["items"][0]["itemId"] == "SFI-SDWAN-OFFER"

    seen_endpoints: list[str] = []

    def _mock_sf(args: list[str]) -> subprocess.CompletedProcess[str]:
        seen_endpoints.append(args[4])
        resp = {
            "totalMrc": "7200.00",
            "totalNrc": "5400.00",
            "totalTcv": "264600.00",
            "effectiveDiscountPct": "0.00",
            "lines": [{"sku": "SFI-SDWAN-OFFER", "mrc": "7200.00", "nrc": "0.00"}],
        }
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps(resp), stderr="")

    live_out = LiveDualOrgRunner(runner=_mock_sf).evaluate_live_scenario(
        scenarios[0],
        source_org="sfi-sbx",
        target_org="rlm-sbx",
        source_engine="sfi",
    )
    assert live_out.report.status == EquivalenceStatus.MATCHED
    assert "/vlocity_cmt/v2/cpq/carts" in seen_endpoints[0]

    res = runner.invoke(cli_app, ["map", str(SFI_DIR), "--json"])
    assert res.exit_code == 0
    assert json.loads(res.stdout)["offers"][0]["sku"] == "SFI-SDWAN-OFFER"

    # Mock SfiExtractor extraction + disk export
    def _mock_sfi_sf(args: list[str]) -> subprocess.CompletedProcess[str]:
        q = args[args.index("--query") + 1]
        if "FROM Product2" in q:
            recs = [
                {
                    "Id": "01tSFI1",
                    "ProductCode": "SFI-FIBER",
                    "Name": "SFI Fiber",
                    "IsActive": True,
                }
            ]
        elif "FROM vlocity_cmt__Catalog__c" in q:
            recs = [{"Id": "CAT1", "Name": "B2B Catalog", "vlocity_cmt__CatalogCode__c": "CAT1"}]
        else:
            recs = []
        return subprocess.CompletedProcess(
            args,
            0,
            stdout=json.dumps({"result": {"records": recs}}),
            stderr="",
        )

    snap = SfiExtractor(runner=_mock_sfi_sf).extract_sfi_snapshot("sfi-demo")
    out_dir = tmp_path / "exported_sfi"
    write_snapshot_dir(snap, out_dir)
    assert (out_dir / "vlocity_epc.json").exists()
    reloaded = load_estate_snapshot(out_dir)
    assert reloaded.products[0]["ProductCode"] == "SFI-FIBER"
