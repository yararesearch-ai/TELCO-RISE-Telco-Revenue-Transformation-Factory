"""Loads a read-only Salesforce CPQ snapshot directory into typed inputs."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class EstateSnapshot:
    """Raw Salesforce CPQ, QCP, Apex, Flow, and integration records."""

    estate_name: str
    products: list[dict[str, Any]]
    features: list[dict[str, Any]]
    options: list[dict[str, Any]]
    product_rules: list[dict[str, Any]]
    price_rules: list[dict[str, Any]]
    lookup_queries: list[dict[str, Any]]
    discount_schedules: list[dict[str, Any]]
    qcp_scripts: list[dict[str, Any]]
    apex_classes: list[dict[str, Any]]
    flows: list[dict[str, Any]]
    integrations: list[dict[str, Any]]
    analytics_reports: list[dict[str, Any]] = field(default_factory=list)
    dashboards: list[dict[str, Any]] = field(default_factory=list)
    permission_sets: list[dict[str, Any]] = field(default_factory=list)
    lwc_components: list[dict[str, Any]] = field(default_factory=list)
    visualforce_pages: list[dict[str, Any]] = field(default_factory=list)
    vlocity_epc_catalogs: list[dict[str, Any]] = field(default_factory=list)
    billing_schedules: list[dict[str, Any]] = field(default_factory=list)
    custom_objects: list[dict[str, Any]] = field(default_factory=list)
    vlocity_epc_details: dict[str, Any] = field(default_factory=dict)


def _read_json(path: Path) -> dict[str, Any]:
    """Read a JSON object from disk, raising FileNotFoundError if absent."""
    if not path.exists():
        raise FileNotFoundError(f"Expected snapshot file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _read_optional_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load_estate_snapshot(source_dir: Path) -> EstateSnapshot:
    """Load all CPQ or SFI metadata snapshot files from a directory."""
    if not source_dir.is_dir():
        raise NotADirectoryError(f"Estate source path is not a directory: {source_dir}")

    products_doc = _read_json(source_dir / "products.json")
    vlocity_epc_doc = _read_optional_json(source_dir / "vlocity_epc.json")
    is_sfi = bool(vlocity_epc_doc)

    reader = _read_optional_json if is_sfi else _read_json
    features_doc = reader(source_dir / "features_and_options.json")
    product_rules_doc = reader(source_dir / "product_rules.json")
    price_rules_doc = reader(source_dir / "price_rules.json")
    discounts_doc = reader(source_dir / "discount_schedules.json")
    qcp_doc = reader(source_dir / "qcp_scripts.json")
    apex_doc = reader(source_dir / "apex_and_flows.json")

    return EstateSnapshot(
        estate_name=products_doc.get("estate_name", source_dir.name),
        products=products_doc.get("records", []),
        features=features_doc.get("features", []),
        options=features_doc.get("options", []),
        product_rules=product_rules_doc.get("records", []),
        price_rules=price_rules_doc.get("price_rules", []),
        lookup_queries=price_rules_doc.get("lookup_queries", []),
        discount_schedules=discounts_doc.get("records", []),
        qcp_scripts=qcp_doc.get("records", []),
        apex_classes=apex_doc.get("apex_classes", []),
        flows=apex_doc.get("flows", []),
        integrations=apex_doc.get("integrations", []),
        analytics_reports=apex_doc.get("analytics_reports", []),
        dashboards=apex_doc.get("dashboards", []),
        permission_sets=apex_doc.get("permission_sets", []),
        lwc_components=apex_doc.get("lwc_components", []),
        visualforce_pages=apex_doc.get("visualforce_pages", []),
        vlocity_epc_catalogs=apex_doc.get("vlocity_epc_catalogs", []),
        billing_schedules=apex_doc.get("billing_schedules", []),
        custom_objects=apex_doc.get("custom_objects", []),
        vlocity_epc_details=vlocity_epc_doc,
    )
