"""Deterministic static analyzer, §6.8 modernisation classifier, and §6.9 reporting mapper."""

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

_QCP_HOOKS = (
    "onInit",
    "onBeforeCalculate",
    "onBeforePriceRules",
    "onAfterPriceRules",
    "onAfterCalculate",
    "isFieldEditable",
    "isFieldVisible",
)

_FIELD_RE = re.compile(r"\b(?:SBQQ__[A-Za-z0-9_]+__c|[A-Z][A-Za-z0-9_]+__c)\b")
_RECORD_ASSIGN_RE = re.compile(
    r"record\[['\"]([A-Za-z0-9_]+__c)['\"]\]\s*="
)
_CALLOUT_RE = re.compile(r"callout:([A-Za-z0-9_]+)", re.IGNORECASE)
_ENDPOINT_RE = re.compile(r"setEndpoint\s*\(\s*['\"]([^'\"]+)['\"]\s*\)")
_HTTP_RE = re.compile(r"\b(?:HttpRequest|Http|WebServiceCallout)\b")
_SOQL_RE = re.compile(r"\[\s*SELECT\b", re.IGNORECASE)
_LOOP_RE = re.compile(r"\b(?:for|while)\s*\(")


def extract_known_skus(code: str, known_skus: set[str]) -> list[str]:
    """Deterministically find any known product SKUs referenced inside source code."""
    clean = [sku for sku in known_skus if sku]
    if not clean or not code:
        return []
    escaped = "|".join(re.escape(sku) for sku in sorted(clean, key=len, reverse=True))
    pattern = re.compile(rf"\b(?:{escaped})\b")
    return sorted(set(pattern.findall(code)))


@dataclass(frozen=True)
class QcpAnalysisResult:
    """Static analysis summary of a Salesforce CPQ QCP JavaScript script."""

    hooks: list[str] = field(default_factory=list)
    referenced_fields: list[str] = field(default_factory=list)
    mutated_fields: list[str] = field(default_factory=list)
    referenced_skus: list[str] = field(default_factory=list)
    uses_async_conn: bool = False


@dataclass(frozen=True)
class ApexAnalysisResult:
    """Static analysis summary of an Apex class or trigger handler."""

    referenced_skus: list[str] = field(default_factory=list)
    referenced_fields: list[str] = field(default_factory=list)
    callouts: list[str] = field(default_factory=list)
    has_http_callout: bool = False
    has_soql: bool = False
    potential_soql_in_loop: bool = False


def analyze_qcp_script(code: str, known_skus: set[str]) -> QcpAnalysisResult:
    """Inspect QCP JS for lifecycle hooks, field reads/writes, and SKU references."""
    if not code:
        return QcpAnalysisResult()

    hooks = [
        hook
        for hook in _QCP_HOOKS
        if re.search(rf"\b(?:function\s+)?{hook}\b", code)
    ]
    referenced_fields = sorted(set(_FIELD_RE.findall(code)))
    mutated_fields = sorted(set(_RECORD_ASSIGN_RE.findall(code)))
    referenced_skus = extract_known_skus(code, known_skus)
    uses_async_conn = "conn.query" in code or "fetch(" in code

    return QcpAnalysisResult(
        hooks=hooks,
        referenced_fields=referenced_fields,
        mutated_fields=mutated_fields,
        referenced_skus=referenced_skus,
        uses_async_conn=uses_async_conn,
    )


def analyze_apex_class(body: str, known_skus: set[str]) -> ApexAnalysisResult:
    """Inspect Apex source for SKU references, custom fields, callouts, and SOQL."""
    if not body:
        return ApexAnalysisResult()

    callouts = sorted(set(_CALLOUT_RE.findall(body) + _ENDPOINT_RE.findall(body)))
    has_http = bool(_HTTP_RE.search(body)) or bool(callouts)
    has_soql = bool(_SOQL_RE.search(body))
    potential_loop_soql = has_soql and bool(_LOOP_RE.search(body))

    return ApexAnalysisResult(
        referenced_skus=extract_known_skus(body, known_skus),
        referenced_fields=sorted(set(_FIELD_RE.findall(body))),
        callouts=callouts,
        has_http_callout=has_http,
        has_soql=has_soql,
        potential_soql_in_loop=potential_loop_soql,
    )


class CodeModernisationRecommendation(BaseModel):
    """§6.8 modernisation disposition for QCP, Apex, LWC, Visualforce, and Flows."""

    component_id: str
    component_name: str
    component_type: str
    action: str
    target_capability: str
    rationale: str
    signals: list[str] = Field(default_factory=list)


class ReportingMigrationItem(BaseModel):
    """§6.9 target Revenue Cloud analytics mapping for legacy CPQ Reports & Dashboards."""

    report_id: str
    source_name: str
    source_type: str
    target_rc_objects: list[str]
    strategy: str
    notes: str


def classify_code_modernisation(
    snapshot: Any,
    known_skus: set[str],
) -> list[CodeModernisationRecommendation]:
    """Classify custom code, UI, and automation into the 6 §6.8 modernisation actions."""
    active_skus = {p["ProductCode"] for p in snapshot.products if p.get("IsActive", True)}
    results: list[CodeModernisationRecommendation] = []

    for qcp in getattr(snapshot, "qcp_scripts", []):
        res = analyze_qcp_script(qcp.get("code", ""), known_skus)
        results.append(
            CodeModernisationRecommendation(
                component_id=qcp["Id"],
                component_name=qcp["Name"],
                component_type="QCP",
                action="Replace with Standard Revenue Cloud",
                target_capability="Pricing Procedure + ExpressionSetDefinition + DecisionMatrix",
                rationale="Custom QCP calculation hooks migrate to declarative Pricing Procedures.",
                signals=res.hooks + res.mutated_fields,
            )
        )

    for ax in getattr(snapshot, "apex_classes", []):
        body = ax.get("Body") or ax.get("body_summary") or ""
        res = analyze_apex_class(body, known_skus)
        skus = set(ax.get("referenced_skus") or res.referenced_skus)
        callouts = ax.get("referenced_integrations") or res.callouts
        only_inactive = bool(skus) and not skus.intersection(active_skus)
        if only_inactive:
            action = "Retire"
            target = "Archive / Decommission"
            reason = "Only references retired or inactive SKUs."
        elif callouts or res.has_http_callout:
            action = "Reimplement via Revenue Cloud APIs"
            target = "TMF645 Service Qualification Callout + Pricing Context Integration"
            reason = "External callouts migrate to Revenue Cloud integration procedures / MuleSoft."
        elif "trigger" in ax.get("Name", "").lower() or "sync" in ax.get("Name", "").lower():
            action = "Replace with Flow"
            target = "Record-Triggered Flow / Platform Event"
            reason = "Synchronous trigger helper converts to declarative Flow."
        else:
            action = "Retain as Extension"
            target = "Apex Invocable Extension"
            reason = "Retain domain-specific calculation behind invocable boundary."
        results.append(
            CodeModernisationRecommendation(
                component_id=ax["Id"],
                component_name=ax["Name"],
                component_type="ApexClass",
                action=action,
                target_capability=target,
                rationale=reason,
                signals=list(callouts) + (["soql_in_loop"] if res.potential_soql_in_loop else []),
            )
        )

    for vf in getattr(snapshot, "visualforce_pages", []):
        results.append(
            CodeModernisationRecommendation(
                component_id=vf["Id"],
                component_name=vf["Name"],
                component_type="Visualforce",
                action="Replace with LWC",
                target_capability="Revenue Cloud Product Configurator / Reusable LWC",
                rationale="Legacy Visualforce UI modernises to reusable Lightning Web Components.",
            )
        )

    for lwc in getattr(snapshot, "lwc_components", []):
        active = bool(lwc.get("Active", True))
        results.append(
            CodeModernisationRecommendation(
                component_id=lwc["Id"],
                component_name=lwc["Name"],
                component_type="LWC",
                action="Replace with LWC" if active else "Retire",
                target_capability=(
                    "Revenue Cloud Extension LWC / Dynamic Quote UI" if active else "Retire"
                ),
                rationale=(
                    "Retarget active LWC data bindings from SBQQ__QuoteLine__c "
                    "to Sales Transaction API."
                ),
            )
        )

    for fl in getattr(snapshot, "flows", []):
        active = bool(fl.get("Active", True))
        results.append(
            CodeModernisationRecommendation(
                component_id=fl["Id"],
                component_name=fl["Name"],
                component_type="Flow",
                action="Replace with Flow" if active else "Retire",
                target_capability=(
                    "Revenue Cloud Approval Policy / Orchestration Flow" if active else "Retire"
                ),
                rationale=(
                    "Align active Flow entry criteria to Revenue Cloud Quote & Approval objects."
                ),
            )
        )

    if getattr(snapshot, "vlocity_epc_details", None):
        from telco_rise.discovery.omnistudio_analyzer import analyze_omnistudio_components

        results.extend(analyze_omnistudio_components(snapshot))

    return results


def run_salesforce_code_analyzer(
    target_path: Path,
    *,
    known_skus: set[str] | None = None,
) -> dict[str, Any]:
    """Run `sf scanner run` if installed, falling back deterministically to static AST checks."""
    sf_bin = shutil.which("sf")
    if sf_bin and target_path.exists():
        proc = subprocess.run(
            [sf_bin, "scanner", "run", "--target", str(target_path), "--format", "json"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                parsed = json.loads(proc.stdout)
                return {
                    "engine": "sf_code_analyzer",
                    "findings_count": len(parsed) if isinstance(parsed, list) else 0,
                    "findings": parsed,
                }
            except json.JSONDecodeError:
                pass

    skus = known_skus or set()
    static_findings: list[dict[str, Any]] = []
    if target_path.is_dir():
        for file_path in sorted(target_path.rglob("*")):
            if file_path.suffix == ".js":
                res = analyze_qcp_script(file_path.read_text(encoding="utf-8"), skus)
                static_findings.append(
                    {
                        "file": str(file_path),
                        "hooks": res.hooks,
                        "fields": res.referenced_fields,
                    }
                )
            elif file_path.suffix == ".cls":
                res = analyze_apex_class(file_path.read_text(encoding="utf-8"), skus)
                static_findings.append(
                    {
                        "file": str(file_path),
                        "callouts": res.callouts,
                        "soql_in_loop": res.potential_soql_in_loop,
                    }
                )
    return {
        "engine": "telco_rise_deterministic_ast_fallback",
        "findings_count": len(static_findings),
        "findings": static_findings,
    }


def generate_reporting_migration_plan(snapshot: Any) -> list[ReportingMigrationItem]:
    """Generate §6.9 target Revenue Cloud analytics mappings for Reports & Dashboards."""
    items: list[ReportingMigrationItem] = []
    for rep in getattr(snapshot, "analytics_reports", []):
        name = rep.get("Name", "CPQ Report")
        lowered = name.lower()
        if "legacy" in lowered or "isdn" in lowered or "archive" in lowered:
            strategy = "Historical Reporting Archive"
            targets = ["Legacy_CPQ_Archive_Snapshot__c"]
        elif "asset" in lowered or "subscription" in lowered or "renewal" in lowered:
            strategy = "Remap to Unified Asset Lifecycle"
            targets = ["Asset", "AssetAction", "AssetStatePeriod"]
        else:
            strategy = "Remap to Revenue Cloud Commercial Objects"
            targets = ["Quote", "QuoteLineItem", "Order", "BillingSchedule"]
        items.append(
            ReportingMigrationItem(
                report_id=rep.get("Id", name),
                source_name=name,
                source_type="Report",
                target_rc_objects=targets,
                strategy=strategy,
                notes=f"Folder: {rep.get('FolderName', 'Unfiled')}",
            )
        )

    for dash in getattr(snapshot, "dashboards", []):
        title = dash.get("Title") or dash.get("Name") or "CPQ Dashboard"
        items.append(
            ReportingMigrationItem(
                report_id=dash.get("Id", title),
                source_name=title,
                source_type="Dashboard",
                target_rc_objects=["Quote", "AssetStatePeriod", "Order", "BillingSchedule"],
                strategy="Dashboard Redesign + Cross-System Coexistence View",
                notes="Consolidate Hybrid Bridge CPQ + Revenue Cloud KPIs.",
            )
        )
    return items
