"""Decimal-exact Revenue Equivalence Engine for Source CPQ vs. Target Revenue Cloud."""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.discovery.scanner import extract_skus_from_code
from telco_rise.schemas.equivalence import (
    EquivalenceReport,
    EquivalenceStatus,
    LineCalculation,
    LineDiff,
    QuoteCalculationSnapshot,
    QuoteEngine,
    QuoteScenario,
)

TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal("100")

# Deterministic sample matrix for DIA_Bandwidth_Region_Matrix__c
_DIA_RATE_MATRIX: dict[tuple[str, str], Decimal] = {
    ("500", "DE-Metro"): Decimal("800.00"),
    ("1000", "DE-Metro"): Decimal("1200.00"),
    ("1000", "EU-Core"): Decimal("1350.00"),
    ("5000", "EU-Core"): Decimal("3200.00"),
}


class ScenarioAssuranceOutcome(BaseModel):
    """Paired snapshots and equivalence report for a single QuoteScenario."""

    scenario_id: str
    scenario_name: str
    source_snapshot: QuoteCalculationSnapshot
    target_snapshot: QuoteCalculationSnapshot
    report: EquivalenceReport


class AssuranceRunResult(BaseModel):
    """Full assurance suite result across canonical quote scenarios."""

    estate_name: str
    approved_proposal_ids: list[str]
    outcomes: list[ScenarioAssuranceOutcome]


def _q(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def load_canonical_scenarios(scenarios_path: Path) -> list[QuoteScenario]:
    """Load and validate canonical QuoteScenario objects from JSON."""
    if not scenarios_path.exists():
        raise FileNotFoundError(f"Canonical scenarios file not found: {scenarios_path}")
    payload = json.loads(scenarios_path.read_text(encoding="utf-8"))
    return [QuoteScenario.model_validate(item) for item in payload.get("scenarios", [])]


def _discount_slab_pct(
    snapshot: EstateSnapshot,
    sku: str,
    site_count: int,
) -> tuple[Decimal, str | None]:
    for sched in snapshot.discount_schedules:
        if sku not in sched.get("target_skus", []):
            continue
        for tier in sched.get("tiers", []):
            lower = int(tier["LowerBound"])
            upper = tier.get("UpperBound")
            if site_count >= lower and (upper is None or site_count < int(upper)):
                return Decimal(str(tier["Discount"])), sched["Name"]
    return Decimal("0"), None


def _active_qcp_ids_for_skus(snapshot: EstateSnapshot, skus: set[str]) -> list[str]:
    matched: list[str] = []
    for qcp in snapshot.qcp_scripts:
        referenced = set(extract_skus_from_code(qcp.get("code", ""), skus))
        if skus.intersection(referenced):
            matched.append(qcp["Id"])
    return matched


def evaluate_quote_snapshot(
    engine: QuoteEngine,
    scenario: QuoteScenario,
    snapshot: EstateSnapshot,
    *,
    approved_proposal_ids: set[str] | None = None,
) -> QuoteCalculationSnapshot:
    """Evaluate a QuoteScenario under Source CPQ or Target Revenue Cloud rules."""
    approved = approved_proposal_ids or set()
    products_by_sku: dict[str, dict[str, Any]] = {
        p["ProductCode"]: p for p in snapshot.products
    }
    apply_qcp = engine == QuoteEngine.SOURCE_CPQ or "a0QEC0000001001" in approved

    total_mrc = Decimal("0.00")
    total_nrc = Decimal("0.00")
    gross_tcv = Decimal("0.00")
    line_breakdown: list[LineCalculation] = []

    for line in scenario.lines:
        prod = products_by_sku.get(line.sku)
        if not prod:
            raise ValueError(f"Unknown SKU in scenario {scenario.scenario_id}: {line.sku}")

        applied_rules: list[str] = []
        charge_type = (prod.get("SBQQ__ChargeType__c") or "One-Time").lower()
        unit_price = Decimal(str(prod.get("ListPrice", "0.00")))

        # Lookup matrix pricing for EC-DIA-BASE
        if line.sku == "EC-DIA-BASE":
            bw = line.selected_attributes.get("Bandwidth_Mbps__c", "1000")
            zone = line.selected_attributes.get("Region_Zone__c", "DE-Metro")
            if (bw, zone) in _DIA_RATE_MATRIX:
                unit_price = _DIA_RATE_MATRIX[(bw, zone)]
                applied_rules.append("DIA Bandwidth Tier Lookup Pricing")

        # SFI / Vlocity CalculationMatrix lookup
        for mat in snapshot.vlocity_epc_details.get("calculation_matrices", []):
            if line.sku not in mat.get("TargetSKUs", []):
                continue
            fields = mat.get("MatchedFields", [])
            for row in mat.get("Rows", []):
                if all(
                    str(line.selected_attributes.get(f, "")) == str(row.get(f, ""))
                    for f in fields
                ):
                    unit_price = Decimal(str(row.get("UnitMRC", unit_price)))
                    applied_rules.append(f"SFI CalculationMatrix: {mat['Name']}")
                    break

        # Custom/Ingested Rate Card matrix_rows lookup (LookupQueries)
        for lq in snapshot.lookup_queries:
            rows = lq.get("matrix_rows", [])
            if not rows:
                continue
            fields = lq.get("matched_fields", [])
            is_base = line.sku in lq.get("target_skus", [])
            is_install = line.sku == lq.get("install_sku")
            if not (is_base or is_install):
                continue
            for row in rows:
                if all(
                    str(line.selected_attributes.get(f, "")) == str(row.get(f, ""))
                    for f in fields
                ):
                    raw_val = (
                        row.get("NRC", "0.00")
                        if is_install
                        else row.get("Effective_MRC", row.get("MRC", "0.00"))
                    )
                    unit_price = Decimal(str(raw_val))
                    applied_rules.append(f"Rate Card Matrix: {lq['Name']}")
                    break

        gross_unit = unit_price
        slab_pct, sched_name = _discount_slab_pct(snapshot, line.sku, scenario.site_count)
        effective_line_disc = max(slab_pct, line.requested_discount_pct)
        if slab_pct > 0 and sched_name and effective_line_disc == slab_pct:
            applied_rules.append(sched_name)
        elif line.requested_discount_pct > 0:
            applied_rules.append("Requested Contractual Discount")

        net_unit = _q(unit_price * (HUNDRED - effective_line_disc) / HUNDRED)

        # Declarative 36-Month Term Installation Waiver
        if (
            line.sku == "EC-NRC-INSTALL"
            and scenario.term_months >= 36
            and scenario.site_count >= 5
        ):
            net_unit = Decimal("0.00")
            applied_rules.append("36-Month Term Installation Waiver")

        # QCP custom JavaScript logic (EuroConnectQCP)
        if apply_qcp and line.sku == "EC-NRC-INSTALL":
            distance_km = Decimal(line.selected_attributes.get("Site_Distance_Km__c", "0"))
            if distance_km > Decimal("10"):
                surcharge = (distance_km - Decimal("10")) * Decimal("85.00")
                net_unit = _q(net_unit + surcharge)
                applied_rules.append("EuroConnectQCP: Distance Surcharge")

        if (
            apply_qcp
            and line.sku == "EC-DIA-BASE"
            and scenario.term_months >= 36
            and scenario.customer_segment == "Strategic"
        ):
            floor = Decimal("850.00")
            if net_unit < floor:
                net_unit = floor
                applied_rules.append("EuroConnectQCP: Strategic Margin Floor")

        qty = line.quantity
        overage_charge = Decimal("0.00")
        if line.usage_units > line.included_pool_units and line.overage_unit_rate > Decimal("0"):
            overage_units = line.usage_units - line.included_pool_units
            overage_charge = _q(overage_units * line.overage_unit_rate)
            applied_rules.append("NaaS / IoT Pooled Usage Overage Rating")

        if charge_type == "one-time":
            line_mrc = Decimal("0.00")
            line_nrc = _q(net_unit * qty + overage_charge)
            gross_tcv += _q(gross_unit * qty + overage_charge)
        else:
            line_mrc = _q(net_unit * qty + overage_charge)
            line_nrc = Decimal("0.00")
            gross_tcv += _q((gross_unit * qty + overage_charge) * Decimal(scenario.term_months))

        total_mrc += line_mrc
        total_nrc += line_nrc
        line_breakdown.append(
            LineCalculation(
                sku=line.sku,
                mrc=line_mrc,
                nrc=line_nrc,
                applied_rules=applied_rules,
            )
        )

    total_mrc = _q(total_mrc)
    total_nrc = _q(total_nrc)
    total_tcv = _q(total_mrc * Decimal(scenario.term_months) + total_nrc)

    if gross_tcv > Decimal("0"):
        eff_disc = _q(((gross_tcv - total_tcv) / gross_tcv) * HUNDRED)
    else:
        eff_disc = Decimal("0.00")

    return QuoteCalculationSnapshot(
        engine=engine,
        total_mrc=total_mrc,
        total_nrc=total_nrc,
        total_tcv=total_tcv,
        effective_discount_pct=eff_disc,
        line_breakdown=line_breakdown,
    )


def evaluate_equivalence(
    scenario: QuoteScenario,
    snapshot: EstateSnapshot,
    *,
    tolerance_amount: Decimal = Decimal("0.01"),
    approved_proposal_ids: set[str] | None = None,
) -> ScenarioAssuranceOutcome:
    """Compare Source CPQ and Target Revenue Cloud calculations for one QuoteScenario."""
    approved = approved_proposal_ids or set()
    source = evaluate_quote_snapshot(QuoteEngine.SOURCE_CPQ, scenario, snapshot)
    target = evaluate_quote_snapshot(
        QuoteEngine.TARGET_REVENUE_CLOUD,
        scenario,
        snapshot,
        approved_proposal_ids=approved,
    )

    mrc_delta = _q(target.total_mrc - source.total_mrc)
    nrc_delta = _q(target.total_nrc - source.total_nrc)
    tcv_delta = _q(target.total_tcv - source.total_tcv)

    scenario_skus = {line.sku for line in scenario.lines}
    qcp_ids = _active_qcp_ids_for_skus(snapshot, scenario_skus)
    unapproved_qcp = [qid for qid in qcp_ids if qid not in approved]

    target_by_sku = {item.sku: item for item in target.line_breakdown}
    line_diffs: list[LineDiff] = []
    for src_line in source.line_breakdown:
        tgt_line = target_by_sku[src_line.sku]
        l_mrc_delta = _q(tgt_line.mrc - src_line.mrc)
        l_nrc_delta = _q(tgt_line.nrc - src_line.nrc)
        if l_mrc_delta != Decimal("0.00") or l_nrc_delta != Decimal("0.00"):
            reason = (
                f"Unapproved human_guided_proposal rule(s): {', '.join(unapproved_qcp)}"
                if unapproved_qcp
                else "Rule calculation divergence between Source CPQ and Target RC."
            )
            line_diffs.append(
                LineDiff(
                    sku=src_line.sku,
                    mrc_delta=l_mrc_delta,
                    nrc_delta=l_nrc_delta,
                    reason=reason,
                )
            )

    if (
        mrc_delta == Decimal("0.00")
        and nrc_delta == Decimal("0.00")
        and tcv_delta == Decimal("0.00")
    ):
        status = EquivalenceStatus.MATCHED
    elif (
        abs(mrc_delta) <= tolerance_amount
        and abs(nrc_delta) <= tolerance_amount
        and abs(tcv_delta) <= tolerance_amount
    ):
        status = EquivalenceStatus.WITHIN_TOLERANCE
    elif unapproved_qcp:
        status = EquivalenceStatus.REVIEW_REQUIRED
    else:
        status = EquivalenceStatus.MISMATCH

    report = EquivalenceReport(
        scenario_id=scenario.scenario_id,
        tolerance_amount=tolerance_amount,
        status=status,
        mrc_delta=mrc_delta,
        nrc_delta=nrc_delta,
        tcv_delta=tcv_delta,
        line_diffs=line_diffs,
        approved_by=(
            "architect-signoff"
            if approved and status == EquivalenceStatus.MATCHED
            else None
        ),
    )

    return ScenarioAssuranceOutcome(
        scenario_id=scenario.scenario_id,
        scenario_name=scenario.name,
        source_snapshot=source,
        target_snapshot=target,
        report=report,
    )


def run_assurance_suite(
    source_dir: Path,
    scenarios_path: Path | None = None,
    *,
    tolerance_amount: Decimal = Decimal("0.01"),
    approved_proposal_ids: set[str] | None = None,
) -> AssuranceRunResult:
    """Run all canonical quote scenarios in a directory against an estate snapshot."""
    snapshot = load_estate_snapshot(source_dir)
    target_scenarios = scenarios_path or (source_dir / "canonical_quotes.json")
    scenarios = load_canonical_scenarios(target_scenarios)
    approved = approved_proposal_ids or set()

    outcomes = [
        evaluate_equivalence(
            scenario,
            snapshot,
            tolerance_amount=tolerance_amount,
            approved_proposal_ids=approved,
        )
        for scenario in scenarios
    ]
    return AssuranceRunResult(
        estate_name=snapshot.estate_name,
        approved_proposal_ids=sorted(approved),
        outcomes=outcomes,
    )
