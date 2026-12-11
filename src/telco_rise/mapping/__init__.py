"""Deterministic CPQ to TelcoOfferIR and Revenue Cloud PCM mapping."""

from telco_rise.mapping.cpq_to_ir import (
    RevenueCloudMappingPlan,
    build_mapping_plan,
    map_cpq_to_ir,
)

__all__ = [
    "RevenueCloudMappingPlan",
    "build_mapping_plan",
    "map_cpq_to_ir",
]
