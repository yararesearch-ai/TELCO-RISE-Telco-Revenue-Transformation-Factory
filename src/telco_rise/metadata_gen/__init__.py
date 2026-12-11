"""Deployable Salesforce Revenue Cloud Metadata XML and OpenAPI contract generator."""

from telco_rise.metadata_gen.generator import (
    MetadataPackageSummary,
    generate_rlm_metadata_package,
)

__all__ = [
    "MetadataPackageSummary",
    "generate_rlm_metadata_package",
]
