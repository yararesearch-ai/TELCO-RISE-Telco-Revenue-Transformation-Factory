"""Tests for TELCO RISE core schemas and synthetic quote fixtures."""

import json
from decimal import Decimal
from pathlib import Path

from telco_rise.schemas import (
    AutomationTier,
    CommercialRole,
    EquivalenceReport,
    EquivalenceStatus,
    PricingRuleIR,
    QuoteScenario,
    SellingModelIR,
    SellingModelType,
    TelcoOfferIR,
)


def test_euroconnect_canonical_quotes_validate() -> None:
    quotes_path = Path("synthetic-data/euroconnect/canonical_quotes.json")
    payload = json.loads(quotes_path.read_text(encoding="utf-8"))
    scenarios = [QuoteScenario.model_validate(item) for item in payload["scenarios"]]

    assert len(scenarios) == 2
    assert scenarios[0].scenario_id == "EC-SCEN-001"
    assert scenarios[0].stubbed_external_services.tax_rate_pct == Decimal("19.0")
    assert scenarios[1].site_count == 10


def test_telco_offer_ir_and_equivalence_decimal_precision() -> None:
    offer = TelcoOfferIR(
        offer_id="offer-dia-01",
        sku="EC-DIA-BASE",
        name="EuroConnect DIA",
        product_family="Enterprise Connectivity",
        commercial_role=CommercialRole.BASE_CONNECTIVITY,
        selling_models=[
            SellingModelIR(
                model_type=SellingModelType.TERM_MONTHLY,
                term_months=36,
                base_price=Decimal("1200.00"),
                currency="EUR",
            )
        ],
        pricing_rules=[
            PricingRuleIR(
                rule_id="PR-001",
                name="QCP Site Distance Surcharge",
                automation_tier=AutomationTier.HUMAN_GUIDED_PROPOSAL,
                target_mechanism="Pricing Procedure + Context Definition",
                source_refs=["SBQQ__CustomScript__c:EuroConnectQCP"],
            )
        ],
    )
    report = EquivalenceReport(
        scenario_id="EC-SCEN-001",
        status=EquivalenceStatus.MATCHED,
        mrc_delta=Decimal("0.00"),
        nrc_delta=Decimal("0.00"),
        tcv_delta=Decimal("0.00"),
    )

    assert offer.selling_models[0].base_price == Decimal("1200.00")
    assert report.status == EquivalenceStatus.MATCHED
