"""Schema 3: Canonical Quote Scenario and Revenue Equivalence contracts."""

from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class QuoteEngine(StrEnum):
    """Quote calculation engine under test."""

    SOURCE_CPQ = "source_cpq"
    TARGET_REVENUE_CLOUD = "target_revenue_cloud"


class EquivalenceStatus(StrEnum):
    """Outcome classification from the Revenue Equivalence Engine."""

    MATCHED = "matched"
    WITHIN_TOLERANCE = "within_tolerance"
    MISMATCH = "mismatch"
    REVIEW_REQUIRED = "review_required"


class ScenarioLine(BaseModel):
    """A single commercial line item in a canonical quote scenario."""

    sku: str
    quantity: Decimal = Field(gt=Decimal("0"))
    selected_attributes: dict[str, str] = Field(default_factory=dict)
    requested_discount_pct: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    usage_units: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    included_pool_units: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    overage_unit_rate: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))


class ExternalServiceStubs(BaseModel):
    """Stubbed external dependencies so pricing equivalence avoids environment drift."""

    tax_rate_pct: Decimal = Field(default=Decimal("0"))
    fx_rate: Decimal = Field(default=Decimal("1"))
    credit_approved: bool = True


class QuoteScenario(BaseModel):
    """Canonical enterprise quote scenario executed against CPQ and Revenue Cloud."""

    scenario_id: str
    name: str
    customer_segment: str
    currency: str = "EUR"
    term_months: int = Field(gt=0)
    site_count: int = Field(default=1, gt=0)
    stubbed_external_services: ExternalServiceStubs = Field(
        default_factory=ExternalServiceStubs
    )
    lines: list[ScenarioLine] = Field(min_length=1)


class LineCalculation(BaseModel):
    """Calculated MRC/NRC charges and applied rules for one quote line."""

    sku: str
    mrc: Decimal
    nrc: Decimal
    applied_rules: list[str] = Field(default_factory=list)


class QuoteCalculationSnapshot(BaseModel):
    """Aggregated quote calculation result from either CPQ or Revenue Cloud."""

    engine: QuoteEngine
    total_mrc: Decimal
    total_nrc: Decimal
    total_tcv: Decimal
    effective_discount_pct: Decimal
    line_breakdown: list[LineCalculation]


class LineDiff(BaseModel):
    """Discrepancy detail between source CPQ and target Revenue Cloud line outputs."""

    sku: str
    mrc_delta: Decimal
    nrc_delta: Decimal
    reason: str


class EquivalenceReport(BaseModel):
    """Auditable comparison report produced by the Revenue Equivalence Engine."""

    scenario_id: str
    tolerance_amount: Decimal = Field(default=Decimal("0.01"))
    status: EquivalenceStatus
    mrc_delta: Decimal
    nrc_delta: Decimal
    tcv_delta: Decimal
    line_diffs: list[LineDiff] = Field(default_factory=list)
    approved_by: str | None = None
