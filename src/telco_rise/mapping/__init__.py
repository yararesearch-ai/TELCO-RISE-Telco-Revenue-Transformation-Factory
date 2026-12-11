"""Deterministic CPQ & SFI to TelcoOfferIR and Revenue Cloud PCM mapping."""

from telco_rise.mapping.cpq_to_ir import (
    RevenueCloudMappingPlan,
    build_mapping_plan,
    map_cpq_to_ir,
    map_estate_to_ir,
)
from telco_rise.mapping.custom_cpq_ingest import RateCardIngestResult, ingest_rate_card_csv
from telco_rise.mapping.federated_consolidator import (
    FederatedConsolidationPlan,
    consolidate_multi_org_estates,
)
from telco_rise.mapping.sfi_to_ir import map_sfi_to_ir

__all__ = [
    "FederatedConsolidationPlan",
    "RateCardIngestResult",
    "RevenueCloudMappingPlan",
    "build_mapping_plan",
    "consolidate_multi_org_estates",
    "ingest_rate_card_csv",
    "map_cpq_to_ir",
    "map_estate_to_ir",
    "map_sfi_to_ir",
]
