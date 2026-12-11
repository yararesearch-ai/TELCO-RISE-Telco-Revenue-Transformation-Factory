"""Schema 7: DRO order decomposition, AssetStatePeriod MACD, and Hybrid Bridge coexistence."""

from enum import StrEnum

from pydantic import BaseModel, Field


class CheckStatus(StrEnum):
    """Status of a Hybrid Bridge coexistence guardrail check."""

    PASS = "pass"
    WARNING = "warning"
    ACTION_REQUIRED = "action_required"


class MigrationPattern(StrEnum):
    """§10.1 Five non-big-bang migration patterns plus the recommended Hybrid Bridge."""

    HYBRID_BRIDGE = "hybrid_bridge"
    NEW_BUSINESS_FIRST = "new_business_first"
    PRODUCT_FAMILY = "product_family"
    CUSTOMER_COHORT = "customer_cohort"
    COMMERCIAL_CAPABILITY = "commercial_capability"
    RENEWAL_LED = "renewal_led"


PATTERN_DESCRIPTIONS: dict[MigrationPattern, str] = {
    MigrationPattern.HYBRID_BRIDGE: "Hybrid Bridge Migration (Patterns 1 + 2 + 5)",
    MigrationPattern.NEW_BUSINESS_FIRST: (
        "Pattern 1 - New Business First (New offers in RC; legacy stays in CPQ)"
    ),
    MigrationPattern.PRODUCT_FAMILY: (
        "Pattern 2 - Product Family Migration (Connectivity first, then SD-WAN & IoT)"
    ),
    MigrationPattern.CUSTOMER_COHORT: (
        "Pattern 3 - Customer Cohort Migration (By segment, region, or renewal window)"
    ),
    MigrationPattern.COMMERCIAL_CAPABILITY: (
        "Pattern 4 - Commercial Capability Migration "
        "(Quoting/pricing first, then orders/assets)"
    ),
    MigrationPattern.RENEWAL_LED: (
        "Pattern 5 - Renewal-led Migration (Transition contracts at renewal or amendment)"
    ),
}


class FulfillmentStep(BaseModel):
    """Single commercial or technical fulfillment step inside DRO decomposition."""

    sequence_order: int
    task_name: str
    layer: str
    target_system: str
    tmf_api: str
    cfs_tag: str
    depends_on: list[str] = Field(default_factory=list)
    supports_partial_fulfillment: bool = True


class DroDecompositionPlan(BaseModel):
    """Commercial-to-technical DRO decomposition for a canonical QuoteScenario."""

    scenario_id: str
    scenario_name: str
    primary_sku: str
    site_count: int
    split_order_strategy: str
    split_order_groups: list[str]
    steps: list[FulfillmentStep]


class MacdActionMapping(BaseModel):
    """Maps legacy CPQ Subscription/Asset operations to Revenue Cloud AssetStatePeriod."""

    macd_operation: str
    legacy_source: str
    target_rc_model: str
    coexistence_note: str


class CoexistenceCheckItem(BaseModel):
    """Result of one Hybrid Bridge coexistence or scaling readiness check."""

    check_id: str
    domain: str
    status: CheckStatus
    rule: str
    remediation: str


class CoexistenceAssessment(BaseModel):
    """Complete DRO decomposition, MACD mapping, and Hybrid Bridge assessment."""

    estate_name: str
    family_filter: str | None = None
    rollout_pattern: str = "Hybrid Bridge Migration (Patterns 1 + 2 + 5)"
    decomposition_plans: list[DroDecompositionPlan]
    macd_mappings: list[MacdActionMapping]
    coexistence_checks: list[CoexistenceCheckItem]
