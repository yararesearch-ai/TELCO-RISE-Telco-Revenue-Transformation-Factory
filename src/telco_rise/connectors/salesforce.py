"""Read-only Salesforce CLI (`sf`) extractor for deep CPQ metadata snapshots."""

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from telco_rise.discovery.code_analyzer import analyze_apex_class, analyze_qcp_script
from telco_rise.discovery.loader import EstateSnapshot
from telco_rise.discovery.redactor import redact_records

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


class SalesforceCLIError(RuntimeError):
    """Raised when the Salesforce CLI is missing or fails on a required command."""


def _default_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


class SalesforceCLIConnector:
    """Read-only `sf data query` connector extracting deep CPQ & Org metadata."""

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner or _default_runner

    def _run_sf_json(self, subargs: list[str], *, optional: bool = False) -> dict[str, Any]:
        if self._runner is _default_runner and shutil.which("sf") is None:
            raise SalesforceCLIError(
                "Salesforce CLI (`sf`) not found on PATH. Install `@salesforce/cli` "
                "and authenticate via `sf org login web --alias <alias>`."
            )

        proc = self._runner(["sf", *subargs, "--json"])
        if proc.returncode != 0:
            if optional:
                return {"result": {"records": []}}
            detail = (proc.stderr or proc.stdout or "").strip()
            raise SalesforceCLIError(f"sf command failed ({' '.join(subargs)}): {detail}")

        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            if optional:
                return {"result": {"records": []}}
            raise SalesforceCLIError(f"Invalid JSON from sf CLI: {exc}") from exc

    def _query(
        self,
        org_alias: str,
        soql: str,
        *,
        tooling: bool = False,
        optional: bool = True,
    ) -> list[dict[str, Any]]:
        args = ["data", "query", "--target-org", org_alias, "--query", soql]
        if tooling:
            args.append("--use-tooling-api")
        payload = self._run_sf_json(args, optional=optional)
        records = payload.get("result", {}).get("records", [])
        return redact_records(records)

    def extract_snapshot(self, org_alias: str) -> EstateSnapshot:
        """Extract read-only CPQ, AST, Report, and Security metadata from `org_alias`."""
        raw_products = self._query(
            org_alias,
            "SELECT Id, ProductCode, Name, Family, IsActive, "
            "SBQQ__SubscriptionPricing__c, SBQQ__SubscriptionTerm__c, "
            "SBQQ__ChargeType__c, SBQQ__BillingFrequency__c "
            "FROM Product2 WHERE ProductCode != null LIMIT 2000",
            optional=False,
        )
        products = [
            {**p, "ProductCode": p.get("ProductCode") or p["Id"]}
            for p in raw_products
        ]
        sku_by_id = {p["Id"]: p["ProductCode"] for p in products}
        known_skus = {p["ProductCode"] for p in products}

        raw_features = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__ConfiguredSKU__c, SBQQ__MinOptionCount__c, "
            "SBQQ__MaxOptionCount__c, SBQQ__Number__c FROM SBQQ__ProductFeature__c LIMIT 2000",
        )
        features = [
            {
                **f,
                "SBQQ__ConfiguredSKU__c": sku_by_id.get(
                    f.get("SBQQ__ConfiguredSKU__c", ""), f.get("SBQQ__ConfiguredSKU__c", "")
                ),
            }
            for f in raw_features
        ]

        raw_options = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__ConfiguredSKU__c, SBQQ__OptionalSKU__c, "
            "SBQQ__Feature__c, SBQQ__Selected__c, SBQQ__Required__c, SBQQ__Quantity__c "
            "FROM SBQQ__ProductOption__c LIMIT 5000",
        )
        options = [
            {
                **o,
                "SBQQ__ConfiguredSKU__c": sku_by_id.get(
                    o.get("SBQQ__ConfiguredSKU__c", ""), o.get("SBQQ__ConfiguredSKU__c", "")
                ),
                "SBQQ__OptionalSKU__c": sku_by_id.get(
                    o.get("SBQQ__OptionalSKU__c", ""), o.get("SBQQ__OptionalSKU__c", "")
                ),
            }
            for o in raw_options
        ]

        # Product Rules + Error Conditions
        raw_prules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Type__c, SBQQ__Active__c, SBQQ__EvaluationEvent__c, "
            "SBQQ__ErrorMessage__c FROM SBQQ__ProductRule__c LIMIT 1000",
        )
        error_conditions = self._query(
            org_alias,
            "SELECT Id, SBQQ__Rule__c, SBQQ__TestedField__c, SBQQ__FilterValue__c "
            "FROM SBQQ__ErrorCondition__c LIMIT 3000",
        )
        conds_by_prule: dict[str, list[dict[str, Any]]] = {}
        for ec in error_conditions:
            conds_by_prule.setdefault(ec.get("SBQQ__Rule__c", ""), []).append(ec)
        product_rules = []
        for pr in raw_prules:
            ecs = conds_by_prule.get(pr["Id"], [])
            matched_skus = sorted(
                {
                    sku
                    for ec in ecs
                    for sku in known_skus
                    if sku in str(ec.get("SBQQ__FilterValue__c") or "")
                }
            )
            product_rules.append(
                {
                    **pr,
                    "target_skus": pr.get("target_skus") or matched_skus,
                    "condition_count": len(ecs),
                }
            )

        # Price Rules + Price Conditions + Price Actions + Lookup Queries
        raw_price_rules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Active__c, SBQQ__EvaluationEvent__c, "
            "SBQQ__EvaluationOrder__c FROM SBQQ__PriceRule__c LIMIT 1000",
        )
        price_conditions = self._query(
            org_alias,
            "SELECT Id, SBQQ__Rule__c, SBQQ__Field__c, SBQQ__Value__c "
            "FROM SBQQ__PriceCondition__c LIMIT 3000",
        )
        price_actions = self._query(
            org_alias,
            "SELECT Id, SBQQ__Rule__c, SBQQ__TargetObject__c, SBQQ__Field__c, "
            "SBQQ__Value__c, SBQQ__SourceLookupField__c FROM SBQQ__PriceAction__c LIMIT 3000",
        )
        lookup_queries = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__LookupObject__c, SBQQ__PriceRule2__c "
            "FROM SBQQ__LookupQuery__c LIMIT 1000",
        )

        pc_by_rule: dict[str, list[dict[str, Any]]] = {}
        for pc in price_conditions:
            pc_by_rule.setdefault(pc.get("SBQQ__Rule__c", ""), []).append(pc)
        pa_by_rule: dict[str, list[dict[str, Any]]] = {}
        for pa in price_actions:
            pa_by_rule.setdefault(pa.get("SBQQ__Rule__c", ""), []).append(pa)
        lq_by_rule: dict[str, list[str]] = {}
        for lq in lookup_queries:
            rid = lq.get("SBQQ__PriceRule2__c")
            if rid:
                lq_by_rule.setdefault(rid, []).append(lq["Id"])

        price_rules = []
        for rule in raw_price_rules:
            r_conds = pc_by_rule.get(rule["Id"], [])
            r_acts = pa_by_rule.get(rule["Id"], [])
            matched_skus = sorted(
                {
                    sku
                    for rec in [*r_conds, *r_acts]
                    for sku in known_skus
                    if sku in str(rec.get("SBQQ__Value__c") or "")
                }
            )
            price_rules.append(
                {
                    **rule,
                    "condition_count": max(1, len(r_conds)),
                    "action_count": max(1, len(r_acts)),
                    "lookup_query_ids": lq_by_rule.get(rule["Id"], []),
                    "target_skus": rule.get("target_skus") or matched_skus,
                }
            )

        # Discount Schedules + Tiers
        raw_schedules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Type__c, SBQQ__DiscountUnit__c "
            "FROM SBQQ__DiscountSchedule__c LIMIT 1000",
        )
        discount_tiers = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Schedule__c, SBQQ__LowerBound__c, "
            "SBQQ__UpperBound__c, SBQQ__Discount__c FROM SBQQ__DiscountTier__c LIMIT 3000",
        )
        tiers_by_sched: dict[str, list[dict[str, Any]]] = {}
        for tier in discount_tiers:
            tiers_by_sched.setdefault(tier.get("SBQQ__Schedule__c", ""), []).append(
                {
                    "Name": tier.get("Name", ""),
                    "LowerBound": tier.get("SBQQ__LowerBound__c", 0),
                    "UpperBound": tier.get("SBQQ__UpperBound__c"),
                    "Discount": tier.get("SBQQ__Discount__c", 0),
                }
            )
        discount_schedules = [
            {**s, "tiers": s.get("tiers") or tiers_by_sched.get(s["Id"], [])}
            for s in raw_schedules
        ]

        # QCP Scripts with static JS analysis
        raw_qcp = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Code__c, SBQQ__QuoteFields__c, SBQQ__QuoteLineFields__c "
            "FROM SBQQ__CustomScript__c LIMIT 200",
        )
        qcp_scripts = []
        for q in raw_qcp:
            code = q.get("SBQQ__Code__c") or q.get("code") or ""
            analysis = analyze_qcp_script(code, known_skus)
            qcp_scripts.append(
                {
                    "Id": q["Id"],
                    "Name": q["Name"],
                    "SBQQ__QuoteFields__c": _split_csv(q.get("SBQQ__QuoteFields__c")),
                    "SBQQ__QuoteLineFields__c": _split_csv(q.get("SBQQ__QuoteLineFields__c")),
                    "code": code,
                    "hooks": analysis.hooks,
                    "referenced_skus": analysis.referenced_skus,
                }
            )

        # Apex Classes with static body inspection
        raw_apex = self._query(
            org_alias,
            "SELECT Id, Name, ApiVersion, Body FROM ApexClass "
            "WHERE NamespacePrefix = null LIMIT 1000",
            tooling=True,
        )
        apex_classes = []
        for ax in raw_apex:
            body = ax.get("Body") or ""
            ax_analysis = analyze_apex_class(body, known_skus)
            apex_classes.append(
                {
                    "Id": ax["Id"],
                    "Name": ax["Name"],
                    "ApiVersion": ax.get("ApiVersion"),
                    "LinesOfCode": (
                        ax.get("LinesOfCode") or (len(body.splitlines()) if body else 50)
                    ),
                    "referenced_skus": ax.get("referenced_skus") or ax_analysis.referenced_skus,
                    "referenced_integrations": (
                        ax.get("referenced_integrations") or ax_analysis.callouts
                    ),
                    "has_http_callout": ax_analysis.has_http_callout,
                    "potential_soql_in_loop": ax_analysis.potential_soql_in_loop,
                }
            )

        flows = self._query(
            org_alias,
            "SELECT Id, ApiName, Label, ProcessType, IsActive FROM FlowDefinitionView LIMIT 1000",
        )
        normalized_flows = [
            {
                "Id": fl.get("Id") or fl.get("ApiName", ""),
                "Name": fl.get("Label") or fl.get("ApiName") or fl.get("Name", ""),
                "ProcessType": fl.get("ProcessType", "Flow"),
                "Active": bool(fl.get("IsActive", fl.get("Active", True))),
            }
            for fl in flows
        ]

        integrations = self._query(
            org_alias,
            "SELECT Id, MasterLabel, DeveloperName FROM NamedCredential LIMIT 500",
            tooling=True,
        )
        normalized_integrations = [
            {
                "Id": integ["Id"],
                "Name": integ.get("DeveloperName") or integ.get("MasterLabel") or integ["Id"],
                "Protocol": "NamedCredential",
                "Direction": "Outbound",
                "CoexistenceCritical": False,
            }
            for integ in integrations
        ]

        # §3.1 Analytics, Security, UI, Vlocity EPC, Billing & Data Model (optional)
        reports = self._query(org_alias, "SELECT Id, Name, FolderName FROM Report LIMIT 500")
        dashboards = self._query(org_alias, "SELECT Id, Title FROM Dashboard LIMIT 200")
        perm_sets = self._query(
            org_alias,
            "SELECT Id, Name, Label FROM PermissionSet WHERE IsOwnedByProfile = false LIMIT 300",
        )
        lwc_components = self._query(
            org_alias,
            "SELECT Id, DeveloperName, MasterLabel FROM LightningComponentBundle LIMIT 500",
            tooling=True,
        )
        visualforce_pages = self._query(
            org_alias,
            "SELECT Id, Name, MasterLabel FROM ApexPage LIMIT 500",
            tooling=True,
        )
        vlocity_epc = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__CatalogCode__c FROM vlocity_cmt__Catalog__c LIMIT 200",
        )
        billing_rules = self._query(
            org_alias,
            "SELECT Id, Name, blng__InitialBillingTrigger__c FROM blng__BillingRule__c LIMIT 200",
        )
        custom_objects = self._query(
            org_alias,
            "SELECT QualifiedApiName, Label FROM EntityDefinition "
            "WHERE IsCustomSetting = false AND QualifiedApiName LIKE '%__c' LIMIT 500",
            tooling=True,
        )

        return EstateSnapshot(
            estate_name=f"Salesforce Org ({org_alias})",
            products=products,
            features=features,
            options=options,
            product_rules=product_rules,
            price_rules=price_rules,
            lookup_queries=lookup_queries,
            discount_schedules=discount_schedules,
            qcp_scripts=qcp_scripts,
            apex_classes=apex_classes,
            flows=normalized_flows,
            integrations=normalized_integrations,
            analytics_reports=reports,
            dashboards=dashboards,
            permission_sets=perm_sets,
            lwc_components=[
                {
                    "Id": c["Id"],
                    "Name": c.get("MasterLabel") or c.get("DeveloperName", c["Id"]),
                    "Active": True,
                }
                for c in lwc_components
            ],
            visualforce_pages=[
                {"Id": v["Id"], "Name": v.get("Name") or v.get("MasterLabel", v["Id"])}
                for v in visualforce_pages
            ],
            vlocity_epc_catalogs=vlocity_epc,
            billing_schedules=billing_rules,
            custom_objects=[
                {
                    "Id": o.get("QualifiedApiName", ""),
                    "Name": o.get("Label") or o.get("QualifiedApiName", ""),
                }
                for o in custom_objects
            ],
        )


def _split_csv(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value.strip():
        return [part.strip() for part in value.replace("\n", ",").split(",") if part.strip()]
    return []


def write_snapshot_dir(snapshot: EstateSnapshot, target_dir: Path) -> None:
    """Persist an extracted (redacted) EstateSnapshot in standard JSON snapshot format."""
    target_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, Any]] = {
        "products.json": {"estate_name": snapshot.estate_name, "records": snapshot.products},
        "features_and_options.json": {
            "features": snapshot.features,
            "options": snapshot.options,
        },
        "product_rules.json": {"records": snapshot.product_rules},
        "price_rules.json": {
            "price_rules": snapshot.price_rules,
            "lookup_queries": snapshot.lookup_queries,
        },
        "discount_schedules.json": {"records": snapshot.discount_schedules},
        "qcp_scripts.json": {"records": snapshot.qcp_scripts},
        "apex_and_flows.json": {
            "apex_classes": snapshot.apex_classes,
            "flows": snapshot.flows,
            "integrations": snapshot.integrations,
            "analytics_reports": snapshot.analytics_reports,
            "dashboards": snapshot.dashboards,
            "permission_sets": snapshot.permission_sets,
            "lwc_components": snapshot.lwc_components,
            "visualforce_pages": snapshot.visualforce_pages,
            "vlocity_epc_catalogs": snapshot.vlocity_epc_catalogs,
            "billing_schedules": snapshot.billing_schedules,
            "custom_objects": snapshot.custom_objects,
        },
    }
    if snapshot.vlocity_epc_details:
        files["vlocity_epc.json"] = snapshot.vlocity_epc_details
    for filename, content in files.items():
        (target_dir / filename).write_text(json.dumps(content, indent=2), encoding="utf-8")
