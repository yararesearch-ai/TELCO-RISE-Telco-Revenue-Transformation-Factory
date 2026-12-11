"""Read-only Salesforce CLI (`sf`) extractor for CPQ metadata snapshots."""

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from telco_rise.discovery.loader import EstateSnapshot
from telco_rise.discovery.redactor import redact_records

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


class SalesforceCLIError(RuntimeError):
    """Raised when the Salesforce CLI is missing or fails on a required command."""


def _default_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


class SalesforceCLIConnector:
    """Read-only `sf data query` connector converting a live org into EstateSnapshot."""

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
        """Extract read-only CPQ metadata from `org_alias` with PII/token redaction."""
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

        product_rules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Type__c, SBQQ__Active__c, SBQQ__EvaluationEvent__c, "
            "SBQQ__ErrorMessage__c FROM SBQQ__ProductRule__c LIMIT 1000",
        )
        price_rules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Active__c, SBQQ__EvaluationEvent__c, "
            "SBQQ__EvaluationOrder__c FROM SBQQ__PriceRule__c LIMIT 1000",
        )
        lookup_queries = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__LookupObject__c FROM SBQQ__LookupQuery__c LIMIT 1000",
        )
        discount_schedules = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Type__c, SBQQ__DiscountUnit__c "
            "FROM SBQQ__DiscountSchedule__c LIMIT 1000",
        )
        raw_qcp = self._query(
            org_alias,
            "SELECT Id, Name, SBQQ__Code__c, SBQQ__QuoteFields__c, SBQQ__QuoteLineFields__c "
            "FROM SBQQ__CustomScript__c LIMIT 200",
        )
        qcp_scripts = [
            {
                "Id": q["Id"],
                "Name": q["Name"],
                "SBQQ__QuoteFields__c": _split_csv(q.get("SBQQ__QuoteFields__c")),
                "SBQQ__QuoteLineFields__c": _split_csv(q.get("SBQQ__QuoteLineFields__c")),
                "code": q.get("SBQQ__Code__c") or q.get("code") or "",
            }
            for q in raw_qcp
        ]

        apex_classes = self._query(
            org_alias,
            "SELECT Id, Name, ApiVersion FROM ApexClass "
            "WHERE NamespacePrefix = null LIMIT 1000",
            tooling=True,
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
        },
    }
    for filename, content in files.items():
        (target_dir / filename).write_text(json.dumps(content, indent=2), encoding="utf-8")
