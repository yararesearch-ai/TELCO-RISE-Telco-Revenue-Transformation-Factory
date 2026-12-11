"""Schema 9: P2 Revenue Innovation Packs and Digital Migration Twin contracts."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from telco_rise.schemas.telco_ir import TelcoOfferIR


class InnovationPack(BaseModel):
    """Reusable P2 telco revenue innovation blueprint (Private 5G, SD-WAN, IoT)."""

    pack_id: str
    name: str
    category: str
    summary: str
    revenue_cloud_capabilities: list[str]
    tm_forum_apis: list[str]
    sample_offer: TelcoOfferIR


class DigitalMigrationTwin(BaseModel):
    """Living end-to-end evidence model connecting legacy CPQ and target Revenue Cloud."""

    estate_name: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    family_filter: str | None = None
    recommended_platform: str
    rollout_pattern: str
    total_discovered_components: int
    disposition_breakdown: dict[str, int]
    mapped_offers_count: int
    registry_state_counts: dict[str, int]
    approved_proposals: list[str]
    equivalence_scenarios_total: int
    equivalence_matched_count: int
    reconciled_contracts_count: int
    variance_contracts_count: int
    coexistence_warnings: list[str]
    tm_forum_apis_covered: list[str]
    readiness_score_pct: int = Field(ge=0, le=100)
    signoff_blockers: list[str] = Field(default_factory=list)
