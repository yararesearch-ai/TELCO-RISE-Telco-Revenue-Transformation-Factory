"""Schema 5: Target Architecture and TM Forum Open API contracts."""

from enum import StrEnum

from pydantic import BaseModel, Field


class ArchitectureLayer(StrEnum):
    """TM Forum ODA / SID responsibility layer."""

    COMMERCIAL_RC = "commercial_revenue_cloud"
    INTEGRATION_ORCHESTRATION = "integration_orchestration"
    OSS_TECHNICAL = "oss_technical_fulfillment"
    BILLING_USAGE = "billing_and_usage"


class TmfApiMapping(BaseModel):
    """Mapping between discovered Salesforce/telco capabilities and TM Forum Open APIs."""

    tmf_id: str
    tmf_name: str
    layer: ArchitectureLayer
    system_owner: str
    source_entities: list[str] = Field(default_factory=list)
    target_capability: str
    notes: str = ""


class DataOwnershipRule(BaseModel):
    """Hybrid Bridge system-of-record boundary for a commercial or technical domain."""

    domain: str
    system_of_record: str
    coexistence_rule: str
    sync_pattern: str


class TargetArchitectureSpec(BaseModel):
    """Complete generated target architecture artefact from RISE Architect."""

    estate_name: str
    family_filter: str | None = None
    recommended_platform: str
    platform_rationale: str
    rollout_pattern: str = "Hybrid Bridge Migration (Patterns 1 + 2 + 5)"
    tmf_mappings: list[TmfApiMapping]
    data_ownership_matrix: list[DataOwnershipRule]
    mermaid_architecture: str
    mermaid_sequence: str
    architecture_decisions: list[str]
