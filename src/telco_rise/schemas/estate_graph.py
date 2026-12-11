"""Schema 1: Estate Graph models for Salesforce CPQ discovery and dependency analysis."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class NodeKind(StrEnum):
    """Supported Salesforce metadata and CPQ component categories."""

    PRODUCT = "Product"
    PRODUCT_FEATURE = "ProductFeature"
    PRODUCT_OPTION = "ProductOption"
    PRODUCT_RULE = "ProductRule"
    PRICE_RULE = "PriceRule"
    DISCOUNT_SCHEDULE = "DiscountSchedule"
    LOOKUP_QUERY = "LookupQuery"
    QCP = "QCP"
    APEX_CLASS = "ApexClass"
    FLOW = "Flow"
    INTEGRATION = "Integration"
    LWC = "LWC"
    VISUALFORCE = "Visualforce"
    VLOCITY_EPC = "VlocityEPC"
    BILLING_SCHEDULE = "BillingSchedule"
    REPORT = "Report"
    DASHBOARD = "Dashboard"
    PERMISSION_SET = "PermissionSet"
    CUSTOM_OBJECT = "CustomObject"


class EdgeRelation(StrEnum):
    """Directed dependency relationships between discovered estate nodes."""

    CONTAINS_FEATURE = "CONTAINS_FEATURE"
    HAS_OPTION = "HAS_OPTION"
    CONSTRAINS = "CONSTRAINS"
    PRICES = "PRICES"
    DISCOUNTS = "DISCOUNTS"
    QUERIES = "QUERIES"
    EXECUTES_QCP = "EXECUTES_QCP"
    CALLS_APEX = "CALLS_APEX"
    TRIGGERS_FLOW = "TRIGGERS_FLOW"
    INTEGRATES_WITH = "INTEGRATES_WITH"


class Disposition(StrEnum):
    """Recommended migration action for a discovered component."""

    MIGRATE_MINIMAL = "migrate_minimal"
    REDESIGN_FOR_RC = "redesign_for_rc"
    RETIRE_OR_CONSOLIDATE = "retire_or_consolidate"
    COEXIST_TEMPORARILY = "coexist_temporarily"


class EstateNode(BaseModel):
    """A single discovered Salesforce CPQ, automation, code, or integration component."""

    id: str
    kind: NodeKind
    name: str
    source_object: str
    source_id: str
    source_org_id: str | None = None
    family: str | None = None
    active: bool = True
    complexity_score: int = Field(ge=1, le=100)
    disposition: Disposition
    target_rc_capability: str
    rationale: str = ""
    attributes: dict[str, Any] = Field(default_factory=dict)


class EstateEdge(BaseModel):
    """A directed dependency edge between two discovered estate nodes."""

    source_id: str
    target_id: str
    relation: EdgeRelation
    evidence: str = ""


class EstateCluster(BaseModel):
    """A connected group of components that share migration dependencies."""

    cluster_id: str
    node_ids: list[str]
    primary_families: list[str]
    max_complexity: int = Field(ge=1, le=100)


class EstateSummary(BaseModel):
    """Aggregated counts and migration metrics across the discovered estate."""

    total_nodes: int
    total_edges: int
    counts_by_kind: dict[str, int]
    counts_by_disposition: dict[str, int]
    average_complexity: float
    cluster_count: int


class EstateGraph(BaseModel):
    """Complete discovered CPQ estate graph produced by RISE Discover."""

    estate_name: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    family_filter: str | None = None
    nodes: list[EstateNode]
    edges: list[EstateEdge]
    clusters: list[EstateCluster]
    summary: EstateSummary
