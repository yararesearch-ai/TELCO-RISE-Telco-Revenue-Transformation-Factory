"""Schema 2: Telco Migration Intermediate Representation (IR)."""

from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class CommercialRole(StrEnum):
    """Commercial classification within a telco enterprise bundle."""

    BASE_CONNECTIVITY = "base_connectivity"
    MANAGED_CPE = "managed_cpe"
    SECURITY_ADDON = "security_addon"
    INSTALLATION_NRC = "installation_nrc"
    SLA_TIER = "sla_tier"
    NETWORK_RESOURCE = "network_resource"


class SellingModelType(StrEnum):
    """Target Revenue Cloud Product Selling Model archetypes."""

    EVERGREEN_MONTHLY = "evergreen_monthly"
    TERM_MONTHLY = "term_monthly"
    ONE_TIME = "one_time"
    USAGE_POOLED = "usage_pooled"


class AutomationTier(StrEnum):
    """Whether a rule maps deterministically or requires human-guided redesign."""

    AUTO_DETERMINISTIC = "auto_deterministic"
    HUMAN_GUIDED_PROPOSAL = "human_guided_proposal"


class ConstraintType(StrEnum):
    """Constraint semantics between commercial components."""

    REQUIRES = "requires"
    EXCLUDES = "excludes"
    AUTO_SELECTS = "auto_selects"


class AttributeIR(BaseModel):
    """Commercial or technical product attribute mapped to PCM Attribute Definitions."""

    code: str
    name: str
    data_type: str
    allowed_values: list[str] = Field(default_factory=list)
    default_value: str | None = None
    is_pricing_driver: bool = False


class SellingModelIR(BaseModel):
    """Charge periodicity and commitment structure for an offer."""

    model_type: SellingModelType
    term_months: int | None = None
    base_price: Decimal
    currency: str = "EUR"


class OfferComponentIR(BaseModel):
    """Child component inside a commercial bundle with fulfillment mapping."""

    component_sku: str
    name: str
    commercial_role: CommercialRole
    min_qty: int = 0
    max_qty: int = 1
    required: bool = False
    technical_service_tag: str | None = None


class PricingRuleIR(BaseModel):
    """Normalized pricing logic mapped from CPQ Price Rules, Discount Schedules, or QCP."""

    rule_id: str
    name: str
    automation_tier: AutomationTier
    target_mechanism: str
    source_refs: list[str]
    notes: str = ""


class ConstraintIR(BaseModel):
    """Normalized product configuration constraint."""

    constraint_id: str
    constraint_type: ConstraintType
    source_sku: str
    target_sku: str
    condition_summary: str
    source_refs: list[str] = Field(default_factory=list)


class TelcoOfferIR(BaseModel):
    """Vendor-neutral telco offer model bridging CPQ metadata to Revenue Cloud PCM."""

    offer_id: str
    sku: str
    name: str
    product_family: str
    commercial_role: CommercialRole
    selling_models: list[SellingModelIR]
    attributes: list[AttributeIR] = Field(default_factory=list)
    child_components: list[OfferComponentIR] = Field(default_factory=list)
    pricing_rules: list[PricingRuleIR] = Field(default_factory=list)
    constraint_rules: list[ConstraintIR] = Field(default_factory=list)
