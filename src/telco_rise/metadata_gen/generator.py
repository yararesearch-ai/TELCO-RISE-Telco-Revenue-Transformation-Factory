"""Generates deployable Salesforce RLM Metadata XML, Context JSON, and OpenAPI specs."""

import json
import re
from pathlib import Path

from lxml import etree
from pydantic import BaseModel

from telco_rise.architect.bss_bridge_gen import generate_bss_bridge_contracts
from telco_rise.discovery.code_analyzer import generate_reporting_migration_plan
from telco_rise.discovery.loader import load_estate_snapshot
from telco_rise.mapping.cpq_to_ir import build_mapping_plan

SF_METADATA_NS = "http://soap.sforce.com/2006/04/metadata"


class MetadataPackageSummary(BaseModel):
    """Summary of generated deployable Revenue Cloud metadata & API artifacts."""

    output_dir: str
    sfdx_project_path: str
    expression_sets: list[str]
    decision_matrices: list[str]
    context_definitions: list[str]
    openapi_specs: list[str]
    raml_specs: list[str] = []
    mulesoft_artifacts: list[str] = []
    split_horizon_guard_path: str | None = None
    reporting_plan_path: str | None = None


def _api_name(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", raw).strip("_")
    return cleaned[:40] or "RISE_Artifact"


def _write_xml(path: Path, root: etree._Element) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    xml_bytes = etree.tostring(
        root,
        xml_declaration=True,
        encoding="UTF-8",
        pretty_print=True,
    )
    path.write_bytes(xml_bytes)
    return str(path)


def _sub(parent: etree._Element, tag: str, text: str | None = None) -> etree._Element:
    elem = etree.SubElement(parent, f"{{{SF_METADATA_NS}}}{tag}")
    if text is not None:
        elem.text = text
    return elem


def _build_expression_set_xml(proc_name: str, offer_sku: str, steps: list[str]) -> etree._Element:
    root = etree.Element(
        f"{{{SF_METADATA_NS}}}ExpressionSetDefinition",
        nsmap={None: SF_METADATA_NS},
    )
    _sub(root, "fullName", proc_name)
    _sub(root, "label", f"RISE Pricing Procedure - {offer_sku}")
    _sub(root, "processType", "Bre")
    _sub(root, "usageType", "PricingProcedure")
    _sub(root, "isActive", "true")

    version = _sub(root, "versions")
    _sub(version, "fullName", f"{proc_name}_V1")
    _sub(version, "versionNumber", "1")
    _sub(version, "isActive", "true")
    for idx, step_name in enumerate(steps, start=1):
        step = _sub(version, "steps")
        _sub(step, "name", _api_name(f"Step_{idx}_{step_name}"))
        _sub(step, "sequenceNumber", str(idx))
        _sub(step, "stepType", "BusinessElement")
    return root


def _build_decision_matrix_xml(
    matrix_name: str,
    label: str,
    input_fields: list[str],
) -> etree._Element:
    root = etree.Element(
        f"{{{SF_METADATA_NS}}}DecisionMatrixDefinition",
        nsmap={None: SF_METADATA_NS},
    )
    _sub(root, "fullName", matrix_name)
    _sub(root, "label", label)
    _sub(root, "type", "Standard")
    _sub(root, "status", "Active")

    for field_name in input_fields:
        col = _sub(root, "columns")
        _sub(col, "name", _api_name(field_name))
        _sub(col, "columnType", "Input")
        _sub(col, "dataType", "Text")

    out_col = _sub(root, "columns")
    _sub(out_col, "name", "UnitPrice")
    _sub(out_col, "columnType", "Output")
    _sub(out_col, "dataType", "Currency")
    return root


def generate_rlm_metadata_package(
    source_dir: Path,
    output_dir: Path,
    *,
    family_filter: str | None = None,
    api_version: str = "62.0",
) -> MetadataPackageSummary:
    """Emit SFDX project, ExpressionSet XML, DecisionMatrix XML, Context JSON, and OpenAPI."""
    snapshot = load_estate_snapshot(source_dir)
    plan = build_mapping_plan(source_dir, family_filter=family_filter)

    output_dir.mkdir(parents=True, exist_ok=True)
    sfdx_path = output_dir / "sfdx-project.json"
    sfdx_path.write_text(
        json.dumps(
            {
                "packageDirectories": [{"path": "force-app", "default": True}],
                "name": "telco-rise-rlm",
                "namespace": "",
                "sfdcLoginUrl": "https://login.salesforce.com",
                "sourceApiVersion": api_version,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    default_dir = output_dir / "force-app" / "main" / "default"
    expression_sets: list[str] = []
    decision_matrices: list[str] = []
    context_definitions: list[str] = []

    for offer in plan.offers:
        proc_name = _api_name(f"RISE_{offer.sku}_Pricing")
        step_names = [r.name for r in offer.pricing_rules] or ["BaseListPrice"]
        es_xml = _build_expression_set_xml(proc_name, offer.sku, step_names)
        es_file = f"{proc_name}.expressionSetDefinition-meta.xml"
        es_path = _write_xml(default_dir / "expressionSetDefinition" / es_file, es_xml)
        expression_sets.append(es_path)

    for lq in snapshot.lookup_queries:
        dm_name = _api_name(lq["Name"])
        dm_xml = _build_decision_matrix_xml(
            dm_name,
            lq["Name"],
            lq.get("matched_fields") or ["AttributeKey"],
        )
        dm_file = f"{dm_name}.decisionMatrixDefinition-meta.xml"
        dm_path = _write_xml(default_dir / "decisionMatrixDefinition" / dm_file, dm_xml)
        decision_matrices.append(dm_path)

    for matrix in snapshot.vlocity_epc_details.get("calculation_matrices", []):
        dm_name = _api_name(matrix["Name"])
        dm_xml = _build_decision_matrix_xml(
            dm_name,
            matrix["Name"],
            matrix.get("MatchedFields") or ["AttributeKey"],
        )
        dm_file = f"{dm_name}.decisionMatrixDefinition-meta.xml"
        dm_path = _write_xml(default_dir / "decisionMatrixDefinition" / dm_file, dm_xml)
        decision_matrices.append(dm_path)

    ctx_path = default_dir / "contextDefinitions" / "RISE_TelcoQuoteContext.contextDefinition.json"
    ctx_path.parent.mkdir(parents=True, exist_ok=True)
    ctx_payload = {
        "name": "RISE_TelcoQuoteContext",
        "sourceObject": "Quote",
        "nodes": [
            {
                "name": "QuoteHeader",
                "attributes": ["Site_Count__c", "SubscriptionTerm", "CustomerSegment"],
            },
            {
                "name": "QuoteLineItem",
                "attributes": [attr.code for attr in plan.attribute_definitions],
            },
        ],
    }
    ctx_path.write_text(json.dumps(ctx_payload, indent=2), encoding="utf-8")
    context_definitions.append(str(ctx_path))

    bridge = generate_bss_bridge_contracts(
        snapshot.estate_name,
        output_dir / "integrations",
    )

    # §6.9 Reporting Migration Plan
    reporting_items = generate_reporting_migration_plan(snapshot)
    reporting_path = output_dir / "reporting" / "reporting-migration-plan.json"
    reporting_path.parent.mkdir(parents=True, exist_ok=True)
    reporting_path.write_text(
        json.dumps([item.model_dump(mode="json") for item in reporting_items], indent=2),
        encoding="utf-8",
    )

    return MetadataPackageSummary(
        output_dir=str(output_dir),
        sfdx_project_path=str(sfdx_path),
        expression_sets=expression_sets,
        decision_matrices=decision_matrices,
        context_definitions=context_definitions,
        openapi_specs=[bridge.openapi_path],
        raml_specs=[bridge.raml_path],
        mulesoft_artifacts=bridge.mulesoft_artifacts,
        split_horizon_guard_path=bridge.split_horizon_guard_path,
        reporting_plan_path=str(reporting_path),
    )
