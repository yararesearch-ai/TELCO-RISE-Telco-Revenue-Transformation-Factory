"""Generates repeatable SFDMU PCM migration bundles and dry-run/live deploy plans."""

import csv
import json
import shutil
import subprocess
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

from telco_rise.discovery.loader import load_estate_snapshot
from telco_rise.mapping.cpq_to_ir import build_mapping_plan
from telco_rise.registry.store import MigrationRegistry
from telco_rise.schemas.deployment import (
    DeployExecutionResult,
    DeploymentStep,
    SfdmuDataPlan,
)
from telco_rise.schemas.registry import MigrationState
from telco_rise.schemas.telco_ir import SellingModelType

DEFAULT_BUNDLE_DIR = Path(".agent-runtime/migration-bundle")
FOUNDATIONS_PIN_PATH = Path("upstream/foundations-pin.json")

_DEFAULT_ORG_FEATURES = [
    "RevenueLifecycleManagement",
    "ProductCatalogManagement",
    "SalesforcePricing",
    "ContextService",
    "DynamicRevenueOrchestrator",
]

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


class SFDMUError(RuntimeError):
    """Raised when bundle validation fails or `sf sfdmu run` returns non-zero."""


def _default_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


def _load_required_org_features() -> list[str]:
    if FOUNDATIONS_PIN_PATH.exists():
        data = json.loads(FOUNDATIONS_PIN_PATH.read_text(encoding="utf-8"))
        features = data.get("required_target_org_features")
        if isinstance(features, list) and features:
            return [str(item) for item in features]
    return list(_DEFAULT_ORG_FEATURES)


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> int:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return len(rows)


def _selling_model_name(model_type: SellingModelType, term_months: int | None) -> str:
    if model_type == SellingModelType.ONE_TIME:
        return "One-Time"
    if model_type == SellingModelType.TERM_MONTHLY:
        return f"Term Monthly ({term_months or 12}m)"
    if model_type == SellingModelType.USAGE_POOLED:
        return "Usage Pooled"
    return "Evergreen Monthly"


def generate_sfdmu_bundle(
    source_dir: Path,
    output_dir: Path = DEFAULT_BUNDLE_DIR,
    *,
    family_filter: str | None = None,
    db_path: Path | None = None,
) -> SfdmuDataPlan:
    """Build SFDMU CSVs, export.json, and deploy/rollback runbook for Revenue Cloud PCM."""
    snapshot = load_estate_snapshot(source_dir)
    plan = build_mapping_plan(source_dir, family_filter=family_filter)
    products_by_sku = {p["ProductCode"]: p for p in snapshot.products}

    approved_ids: set[str] = set()
    if db_path and db_path.exists():
        approved_ids = MigrationRegistry(db_path).approved_proposal_ids()

    gated = [
        f"{item.rule_id} ({item.name})"
        for item in plan.human_review_items
        if item.rule_id not in approved_ids
    ]

    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. AttributeDefinition.csv
    attr_rows = [
        {
            "Code": attr.code,
            "Name": attr.name,
            "DataType": attr.data_type,
            "DefaultValue": attr.default_value or "",
        }
        for attr in plan.attribute_definitions
    ]

    # 2. ProductSellingModel.csv
    selling_model_rows_by_name: dict[str, dict[str, Any]] = {}
    for offer in plan.offers:
        for sm in offer.selling_models:
            sm_name = _selling_model_name(sm.model_type, sm.term_months)
            if sm_name not in selling_model_rows_by_name:
                is_one_time = sm.model_type == SellingModelType.ONE_TIME
                selling_model_rows_by_name[sm_name] = {
                    "Name": sm_name,
                    "SellingModelType": "OneTime" if is_one_time else "TermDefined",
                    "PricingTerm": "" if is_one_time else (sm.term_months or 1),
                    "PricingTermUnit": "" if is_one_time else "Months",
                    "Status": "Active",
                }

    # 3. Product2.csv & 5. PricebookEntry.csv & 4. ProductRelatedComponent.csv
    product_rows_by_sku: dict[str, dict[str, Any]] = {}
    pricebook_rows_by_sku: dict[str, dict[str, Any]] = {}
    component_rows: list[dict[str, Any]] = []

    for offer in plan.offers:
        base_sm = offer.selling_models[0]
        product_rows_by_sku[offer.sku] = {
            "ProductCode": offer.sku,
            "Name": offer.name,
            "Family": offer.product_family,
            "IsActive": "true",
            "CommercialRole__c": offer.commercial_role.value,
            "TechnicalServiceTag__c": "",
        }
        pricebook_rows_by_sku[offer.sku] = {
            "ProductCode": offer.sku,
            "CurrencyIsoCode": base_sm.currency,
            "UnitPrice": str(base_sm.base_price),
            "IsActive": "true",
        }

        for comp in offer.child_components:
            raw_comp = products_by_sku.get(comp.component_sku, {})
            comp_price = Decimal(str(raw_comp.get("ListPrice", "0.00"))).quantize(
                Decimal("0.01")
            )
            product_rows_by_sku[comp.component_sku] = {
                "ProductCode": comp.component_sku,
                "Name": comp.name,
                "Family": offer.product_family,
                "IsActive": "true",
                "CommercialRole__c": comp.commercial_role.value,
                "TechnicalServiceTag__c": comp.technical_service_tag or "",
            }
            pricebook_rows_by_sku[comp.component_sku] = {
                "ProductCode": comp.component_sku,
                "CurrencyIsoCode": base_sm.currency,
                "UnitPrice": str(comp_price),
                "IsActive": "true",
            }
            component_rows.append(
                {
                    "ParentProductCode": offer.sku,
                    "ChildProductCode": comp.component_sku,
                    "MinUnitQuantity": comp.min_qty,
                    "MaxUnitQuantity": comp.max_qty,
                    "IsComponentRequired": str(comp.required).lower(),
                }
            )

    csv_counts = {
        "AttributeDefinition.csv": _write_csv(
            output_dir / "AttributeDefinition.csv",
            ["Code", "Name", "DataType", "DefaultValue"],
            attr_rows,
        ),
        "ProductSellingModel.csv": _write_csv(
            output_dir / "ProductSellingModel.csv",
            ["Name", "SellingModelType", "PricingTerm", "PricingTermUnit", "Status"],
            list(selling_model_rows_by_name.values()),
        ),
        "Product2.csv": _write_csv(
            output_dir / "Product2.csv",
            [
                "ProductCode",
                "Name",
                "Family",
                "IsActive",
                "CommercialRole__c",
                "TechnicalServiceTag__c",
            ],
            list(product_rows_by_sku.values()),
        ),
        "ProductRelatedComponent.csv": _write_csv(
            output_dir / "ProductRelatedComponent.csv",
            [
                "ParentProductCode",
                "ChildProductCode",
                "MinUnitQuantity",
                "MaxUnitQuantity",
                "IsComponentRequired",
            ],
            component_rows,
        ),
        "PricebookEntry.csv": _write_csv(
            output_dir / "PricebookEntry.csv",
            ["ProductCode", "CurrencyIsoCode", "UnitPrice", "IsActive"],
            list(pricebook_rows_by_sku.values()),
        ),
    }

    export_json: dict[str, Any] = {
        "prompt": False,
        "excludeIdsFromCSVFiles": True,
        "objects": [
            {
                "query": "SELECT Code, Name, DataType, DefaultValue FROM AttributeDefinition",
                "operation": "Upsert",
                "externalId": "Code",
            },
            {
                "query": (
                    "SELECT Name, SellingModelType, PricingTerm, PricingTermUnit, Status "
                    "FROM ProductSellingModel"
                ),
                "operation": "Upsert",
                "externalId": "Name",
            },
            {
                "query": "SELECT ProductCode, Name, Family, IsActive FROM Product2",
                "operation": "Upsert",
                "externalId": "ProductCode",
            },
            {
                "query": (
                    "SELECT ParentProductId, ChildProductId, MinUnitQuantity, "
                    "MaxUnitQuantity, IsComponentRequired FROM ProductRelatedComponent"
                ),
                "operation": "Upsert",
                "externalId": "ParentProductId;ChildProductId",
            },
            {
                "query": (
                    "SELECT Product2Id, CurrencyIsoCode, UnitPrice, IsActive "
                    "FROM PricebookEntry"
                ),
                "operation": "Upsert",
                "externalId": "Product2Id;CurrencyIsoCode",
            },
        ],
    }
    (output_dir / "export.json").write_text(
        json.dumps(export_json, indent=2), encoding="utf-8"
    )

    bundle_name = f"pcm-{(family_filter or 'all').lower().replace(' ', '-')}"
    steps = [
        DeploymentStep(
            step_order=1,
            phase="Pre-Flight",
            target_object="OrgFeatures",
            operation="Verify",
            record_count=len(_load_required_org_features()),
            command="sf org display --target-org <target-org> --json",
            rollback_hint="No org changes made; enable missing RLM features in scratch def.",
        ),
        DeploymentStep(
            step_order=2,
            phase="PCM Data Load",
            target_object="AttributeDefinition -> Product2 -> ProductRelatedComponent",
            operation="Upsert (SFDMU)",
            record_count=sum(csv_counts.values()),
            command=(
                f"sf sfdmu run --sourceusername csvfile --targetusername <target-org> "
                f"--path {output_dir}"
            ),
            rollback_hint=(
                "Deactivate or delete inserted Product2/ProductRelatedComponent records "
                "using SFDMU backup extract taken prior to load."
            ),
        ),
        DeploymentStep(
            step_order=3,
            phase="Post-Deploy Equivalence",
            target_object="QuoteScenario",
            operation="Validate",
            record_count=len(plan.offers),
            command=f"rise assure {source_dir}",
            rollback_hint="Keep traffic routed to legacy CPQ under Hybrid Bridge until matched.",
        ),
    ]

    rollback_plan = [
        "1. Capture pre-load SFDMU backup (`--targetusername csvfile`) before sandbox write.",
        "2. On validation failure, revert inserted PCM rows by `ProductCode` external ID.",
        "3. Keep Hybrid Bridge traffic routed to source CPQ until `rise assure` reports `matched`.",
    ]

    data_plan = SfdmuDataPlan(
        bundle_name=bundle_name,
        estate_name=plan.estate_name,
        family_filter=family_filter,
        output_dir=str(output_dir),
        required_org_features=_load_required_org_features(),
        gated_approvals=gated,
        csv_files=csv_counts,
        export_json=export_json,
        deployment_steps=steps,
        rollback_plan=rollback_plan,
    )

    (output_dir / "deploy-manifest.json").write_text(
        data_plan.model_dump_json(indent=2), encoding="utf-8"
    )
    (output_dir / "DEPLOY_RUNBOOK.md").write_text(
        _render_runbook_markdown(data_plan), encoding="utf-8"
    )
    return data_plan


def _render_runbook_markdown(plan: SfdmuDataPlan) -> str:
    lines = [
        f"# SFDMU Sandbox Deployment Runbook - {plan.bundle_name}",
        "",
        f"- **Estate:** {plan.estate_name}",
        f"- **Family Scope:** {plan.family_filter or 'All'}",
        f"- **Required Org Features:** {', '.join(plan.required_org_features)}",
        f"- **Gated Human Approvals:** {', '.join(plan.gated_approvals) or 'None (cleared)'}",
        "",
        "## Generated CSV Artifacts",
        "",
        "| File | Records |",
        "|---|---:|",
    ]
    for fname, count in plan.csv_files.items():
        lines.append(f"| `{fname}` | {count} |")

    lines.extend(["", "## Execution Sequence", ""])
    for step in plan.deployment_steps:
        lines.append(
            f"{step.step_order}. **{step.phase}** (`{step.target_object}`): `{step.command}`"
        )

    lines.extend(["", "## Rollback Plan", ""])
    lines.extend(plan.rollback_plan)
    return "\n".join(lines) + "\n"


def execute_sfdmu_bundle(
    bundle_dir: Path,
    *,
    target_org: str | None = None,
    dry_run: bool = True,
    db_path: Path | None = None,
    runner: CommandRunner | None = None,
) -> DeployExecutionResult:
    """Validate a bundle (`dry_run=True`) or run `sf sfdmu run` against a target sandbox."""
    manifest_path = bundle_dir / "deploy-manifest.json"
    export_path = bundle_dir / "export.json"
    if not manifest_path.exists() or not export_path.exists():
        raise SFDMUError(f"Invalid bundle directory (missing manifest/export.json): {bundle_dir}")

    manifest = SfdmuDataPlan.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    validated_files = ["export.json", "deploy-manifest.json"]
    for csv_name in manifest.csv_files:
        csv_path = bundle_dir / csv_name
        if not csv_path.exists():
            raise SFDMUError(f"Missing expected SFDMU CSV artifact: {csv_path}")
        validated_files.append(csv_name)

    if dry_run:
        return DeployExecutionResult(
            bundle_dir=str(bundle_dir),
            target_org=target_org,
            dry_run=True,
            status="dry_run_validated",
            validated_files=validated_files,
            notes="All SFDMU CSVs and export.json verified locally; no org mutations performed.",
        )

    if not target_org:
        raise SFDMUError("--org <alias> is required when executing a non-dry-run deployment.")

    exec_runner = runner or _default_runner
    if exec_runner is _default_runner and shutil.which("sf") is None:
        raise SFDMUError("Salesforce CLI (`sf`) not found on PATH for live SFDMU execution.")

    proc = exec_runner(
        [
            "sf",
            "sfdmu",
            "run",
            "--sourceusername",
            "csvfile",
            "--targetusername",
            target_org,
            "--path",
            str(bundle_dir),
        ]
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise SFDMUError(f"sf sfdmu run failed: {detail}")

    migrated_ids: list[str] = []
    if db_path and db_path.exists():
        reg = MigrationRegistry(db_path)
        existing_ids = {rec.entity_id for rec in reg.list_records()}
        with (bundle_dir / "Product2.csv").open("r", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                entity_id = f"product:{row['ProductCode']}"
                if entity_id in existing_ids:
                    reg.transition(
                        entity_id,
                        MigrationState.MIGRATED,
                        actor=f"rise-deploy:{target_org}",
                        comment="Deployed to sandbox via SFDMU bundle",
                    )
                    migrated_ids.append(entity_id)

    return DeployExecutionResult(
        bundle_dir=str(bundle_dir),
        target_org=target_org,
        dry_run=False,
        status="deployed",
        validated_files=validated_files,
        migrated_entity_ids=migrated_ids,
        notes=f"Executed SFDMU bundle against {target_org}.",
    )
