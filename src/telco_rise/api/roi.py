"""Editable Business Value & ROI Calculator (§4.2 of the TELCO RISE Blueprint)."""

from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, Field

TWO_PLACES = Decimal("0.01")


class RoiScenario(StrEnum):
    """Three transformation scenarios from §4.2."""

    MINIMAL_MIGRATION = "minimal_migration"
    SELECTIVE_TRANSFORMATION = "selective_transformation"
    BUSINESS_REINVENTION = "business_reinvention"


class RoiInput(BaseModel):
    """Customer-editable baseline commercial and engineering parameters."""

    scenario: RoiScenario = RoiScenario.SELECTIVE_TRANSFORMATION
    product_count: int = Field(default=400, ge=1)
    annual_quotes: int = Field(default=2400, ge=1)
    avg_quote_turnaround_days: Decimal = Field(default=Decimal("5.0"), gt=Decimal("0"))
    manual_approvals_pct: Decimal = Field(
        default=Decimal("35.0"), ge=Decimal("0"), le=Decimal("100")
    )
    order_fallout_pct: Decimal = Field(
        default=Decimal("8.0"), ge=Decimal("0"), le=Decimal("100")
    )
    annual_cpq_maintenance_eur: Decimal = Field(default=Decimal("850000.00"), ge=Decimal("0"))
    annual_revenue_eur: Decimal = Field(default=Decimal("120000000.00"), ge=Decimal("0"))


class RoiEstimate(BaseModel):
    """Editable, non-guaranteed ROI projection with explicit assumptions."""

    scenario: RoiScenario
    estimated_investment_eur: Decimal
    estimated_duration_months: int
    annual_operational_savings_eur: Decimal
    annual_revenue_upside_eur: Decimal
    projected_quote_turnaround_days: Decimal
    payback_months: Decimal
    confidence_level: str
    assumptions: list[str]


_SCENARIO_FACTORS: dict[RoiScenario, dict[str, Decimal | int | str]] = {
    RoiScenario.MINIMAL_MIGRATION: {
        "investment_base": Decimal("450000.00"),
        "per_product_eur": Decimal("450.00"),
        "duration_months": 5,
        "maint_reduction": Decimal("0.15"),
        "fallout_reduction": Decimal("0.20"),
        "quote_speedup": Decimal("0.25"),
        "revenue_uplift": Decimal("0.002"),
        "confidence": "High (bounded scope, minimal process redesign)",
    },
    RoiScenario.SELECTIVE_TRANSFORMATION: {
        "investment_base": Decimal("750000.00"),
        "per_product_eur": Decimal("650.00"),
        "duration_months": 8,
        "maint_reduction": Decimal("0.32"),
        "fallout_reduction": Decimal("0.50"),
        "quote_speedup": Decimal("0.60"),
        "revenue_uplift": Decimal("0.008"),
        "confidence": "Medium-High (depends on catalog rationalisation & QCP sign-off)",
    },
    RoiScenario.BUSINESS_REINVENTION: {
        "investment_base": Decimal("1250000.00"),
        "per_product_eur": Decimal("900.00"),
        "duration_months": 12,
        "maint_reduction": Decimal("0.42"),
        "fallout_reduction": Decimal("0.70"),
        "quote_speedup": Decimal("0.80"),
        "revenue_uplift": Decimal("0.018"),
        "confidence": "Medium (requires new digital/usage commercial operating model)",
    },
}


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def estimate_roi(params: RoiInput) -> RoiEstimate:
    """Compute an editable, traceable ROI projection using Decimal arithmetic."""
    cfg = _SCENARIO_FACTORS[params.scenario]
    investment = _q(
        Decimal(cfg["investment_base"])
        + Decimal(params.product_count) * Decimal(cfg["per_product_eur"])
    )
    maint_savings = params.annual_cpq_maintenance_eur * Decimal(cfg["maint_reduction"])
    # Each percentage point of fallout avoided recovers ~0.04% of annual revenue leakage/rework
    fallout_savings = (
        params.annual_revenue_eur
        * (params.order_fallout_pct / Decimal("100"))
        * Decimal("0.05")
        * Decimal(cfg["fallout_reduction"])
    )
    approval_savings = (
        Decimal(params.annual_quotes)
        * (params.manual_approvals_pct / Decimal("100"))
        * Decimal("180.00")
        * Decimal(cfg["quote_speedup"])
    )
    op_savings = _q(maint_savings + fallout_savings + approval_savings)
    rev_upside = _q(params.annual_revenue_eur * Decimal(cfg["revenue_uplift"]))

    total_annual_benefit = op_savings + rev_upside
    if total_annual_benefit > Decimal("0"):
        payback = _q((investment / total_annual_benefit) * Decimal("12"))
    else:
        payback = Decimal("0.00")

    projected_days = _q(
        params.avg_quote_turnaround_days * (Decimal("1") - Decimal(cfg["quote_speedup"]))
    )

    maint_pct = int(Decimal(cfg["maint_reduction"]) * 100)
    fallout_pct = int(Decimal(cfg["fallout_reduction"]) * 100)
    assumptions = [
        f"Maintenance reduction factor: {maint_pct}% of annual CPQ spend.",
        (
            f"Order fallout reduction: {fallout_pct}% of baseline "
            f"{params.order_fallout_pct}% fallout."
        ),
        "Approval automation assumes EUR 180 blended sales/ops handling cost per manual approval.",
        "Estimates are editable planning baselines, not guaranteed financial savings.",
    ]

    return RoiEstimate(
        scenario=params.scenario,
        estimated_investment_eur=investment,
        estimated_duration_months=int(cfg["duration_months"]),
        annual_operational_savings_eur=op_savings,
        annual_revenue_upside_eur=rev_upside,
        projected_quote_turnaround_days=projected_days,
        payback_months=payback,
        confidence_level=str(cfg["confidence"]),
        assumptions=assumptions,
    )
