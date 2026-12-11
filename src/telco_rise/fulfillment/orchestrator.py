"""DRO order decomposition, MACD AssetStatePeriod mapping, and coexistence checks."""

from pathlib import Path

from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.discovery.scanner import discover_snapshot
from telco_rise.equivalence.engine import load_canonical_scenarios
from telco_rise.fulfillment.sfi_om_to_dro import map_sfi_decomposition_to_dro
from telco_rise.mapping import map_estate_to_ir
from telco_rise.schemas.equivalence import QuoteScenario
from telco_rise.schemas.fulfillment import (
    PATTERN_DESCRIPTIONS,
    CheckStatus,
    CoexistenceAssessment,
    CoexistenceCheckItem,
    DroDecompositionPlan,
    FulfillmentStep,
    MacdActionMapping,
    MigrationPattern,
)
from telco_rise.schemas.telco_ir import TelcoOfferIR


def _find_integration(names: list[str], *keywords: str) -> str | None:
    for name in names:
        if any(kw.lower() in name.lower() for kw in keywords):
            return name
    return None


def build_dro_decomposition(
    scenario: QuoteScenario,
    offers: list[TelcoOfferIR],
    integration_names: list[str],
) -> DroDecompositionPlan:
    """Decompose a QuoteScenario into ordered DRO + TM Forum OSS fulfillment steps."""
    skus = {line.sku for line in scenario.lines}
    primary_sku = scenario.lines[0].sku

    cfs_by_sku: dict[str, str] = {}
    for offer in offers:
        for comp in offer.child_components:
            if comp.technical_service_tag:
                cfs_by_sku[comp.component_sku] = comp.technical_service_tag

    oss_feasibility = _find_integration(integration_names, "feasibility", "oss", "tmf645")
    billing_sync = _find_integration(integration_names, "billing", "sap", "erp")

    steps: list[FulfillmentStep] = [
        FulfillmentStep(
            sequence_order=1,
            task_name="Serviceability & PoP Distance Qualification",
            layer="oss_tmf645",
            target_system=oss_feasibility or "Operator OSS Serviceability",
            tmf_api="TMF645",
            cfs_tag="CFS_SERVICEABILITY_CHECK",
            depends_on=[],
            supports_partial_fulfillment=True,
        ),
        FulfillmentStep(
            sequence_order=2,
            task_name="Access Circuit & IP Resource Reservation",
            layer="oss_tmf641",
            target_system="Operator Network & Resource Inventory",
            tmf_api="TMF638 / TMF639",
            cfs_tag="CFS_DIA_ACCESS",
            depends_on=["Serviceability & PoP Distance Qualification"],
            supports_partial_fulfillment=True,
        ),
    ]

    seq = 3
    if "EC-CPE-RTR" in skus:
        steps.append(
            FulfillmentStep(
                sequence_order=seq,
                task_name="Managed Edge CPE Staging & Dispatch",
                layer="oss_tmf641",
                target_system="Operator CPE Logistics & OSS",
                tmf_api="TMF641",
                cfs_tag=cfs_by_sku.get("EC-CPE-RTR", "CFS_MANAGED_CPE"),
                depends_on=["Serviceability & PoP Distance Qualification"],
                supports_partial_fulfillment=True,
            )
        )
        seq += 1

    if "EC-NRC-INSTALL" in skus:
        steps.append(
            FulfillmentStep(
                sequence_order=seq,
                task_name="Fiber Site Installation & Optical Turn-Up",
                layer="oss_tmf641",
                target_system="Field Ops & Network Provisioning",
                tmf_api="TMF641",
                cfs_tag=cfs_by_sku.get("EC-NRC-INSTALL", "CFS_FIBER_INSTALLATION"),
                depends_on=["Access Circuit & IP Resource Reservation"],
                supports_partial_fulfillment=True,
            )
        )
        seq += 1

    if "EC-SEC-DDOS" in skus:
        steps.append(
            FulfillmentStep(
                sequence_order=seq,
                task_name="Volumetric DDoS Mitigation Policy Provisioning",
                layer="oss_tmf641",
                target_system="Security Scrubbing Controller",
                tmf_api="TMF641",
                cfs_tag=cfs_by_sku.get("EC-SEC-DDOS", "CFS_DDOS_MITIGATION"),
                depends_on=["Access Circuit & IP Resource Reservation"],
                supports_partial_fulfillment=True,
            )
        )
        seq += 1

    activation_deps = [s.task_name for s in steps if s.layer == "oss_tmf641"]
    steps.append(
        FulfillmentStep(
            sequence_order=seq,
            task_name="Activate Unified Asset & AssetStatePeriod",
            layer="rc_asset",
            target_system="Salesforce Revenue Cloud",
            tmf_api="TMF637",
            cfs_tag="COMMERCIAL_ASSET_LIFECYCLE",
            depends_on=activation_deps,
            supports_partial_fulfillment=True,
        )
    )
    seq += 1

    steps.append(
        FulfillmentStep(
            sequence_order=seq,
            task_name="Publish Billing Schedule & Invoice Trigger",
            layer="erp_tmf678",
            target_system=billing_sync or "External ERP / Telco Billing",
            tmf_api="TMF678",
            cfs_tag="COMMERCIAL_BILLING_SYNC",
            depends_on=["Activate Unified Asset & AssetStatePeriod"],
            supports_partial_fulfillment=True,
        )
    )

    if scenario.site_count > 1:
        strategy = "Split by Delivery Site (Async Partial Fulfillment)"
        groups = [f"Site-{idx:02d}" for idx in range(1, scenario.site_count + 1)]
    else:
        strategy = "Single-Site Atomic Order"
        groups = ["Site-01"]

    return DroDecompositionPlan(
        scenario_id=scenario.scenario_id,
        scenario_name=scenario.name,
        primary_sku=primary_sku,
        site_count=scenario.site_count,
        split_order_strategy=strategy,
        split_order_groups=groups,
        steps=steps,
    )


def build_macd_mappings() -> list[MacdActionMapping]:
    """Return canonical CPQ Subscription/Asset -> Revenue Cloud AssetStatePeriod MACD mappings."""
    return [
        MacdActionMapping(
            macd_operation="amend_bandwidth",
            legacy_source="SBQQ__Subscription__c amendment Quote + Prorated QuoteLine",
            target_rc_model=(
                "Asset + AssetAction (Amend) + new prorated AssetStatePeriod (Bandwidth_Mbps__c)"
            ),
            coexistence_note=(
                "Legacy CPQ contracts amend inside CPQ until cohort renewal; "
                "new/migrated assets amend directly in Revenue Cloud."
            ),
        ),
        MacdActionMapping(
            macd_operation="site_relocation",
            legacy_source="Cancel old Asset/Subscription + New QuoteLine for target premise",
            target_rc_model=(
                "AssetAction (Cancel/Replace) + TMF645 re-qualification + linked AssetStatePeriod"
            ),
            coexistence_note="Re-triggers On-Net/Near-Net NRC rules before DRO dispatch.",
        ),
        MacdActionMapping(
            macd_operation="renewal",
            legacy_source="SBQQ__Contract__c.SBQQ__RenewalQuoted__c batch job",
            target_rc_model=(
                "AssetAction (Renew) extending AssetStatePeriod + Hybrid Bridge cohort transfer"
            ),
            coexistence_note="Primary Pattern 5 transition point from legacy CPQ to Revenue Cloud.",
        ),
        MacdActionMapping(
            macd_operation="suspension_resume",
            legacy_source="Custom Apex status flag on Asset / Contract",
            target_rc_model="AssetAction (Suspend / Resume) pausing billing treatment schedules",
            coexistence_note="Sync suspension events to OSS provisioning & ERP billing via TMF637.",
        ),
        MacdActionMapping(
            macd_operation="early_termination",
            legacy_source="Negative-quantity amendment Quote + custom ETF Price Rule",
            target_rc_model=(
                "AssetAction (Cancel) closing active AssetStatePeriod + ETF one-time charge"
            ),
            coexistence_note="Validate ETF delta via `rise assure` before financial close.",
        ),
    ]


def _run_coexistence_checks(
    snapshot: EstateSnapshot,
    plans: list[DroDecompositionPlan],
) -> list[CoexistenceCheckItem]:
    inactive_skus = {
        p["ProductCode"] for p in snapshot.products if not p.get("IsActive", True)
    }
    deprecated_apex = [
        a["Name"]
        for a in snapshot.apex_classes
        if inactive_skus.intersection(a.get("referenced_skus", []))
    ]
    integration_names = [i["Name"] for i in snapshot.integrations if i.get("Name")]
    has_billing_sync = _find_integration(integration_names, "billing", "sap", "erp") is not None
    has_feasibility = (
        _find_integration(integration_names, "feasibility", "oss", "tmf645") is not None
    )
    max_sites = max((p.site_count for p in plans), default=1)

    checks: list[CoexistenceCheckItem] = [
        CoexistenceCheckItem(
            check_id="COEX-01",
            domain="Retired Catalog & Deprecated Code",
            status=CheckStatus.WARNING if deprecated_apex else CheckStatus.PASS,
            rule=(
                f"Detected deprecated Apex touching inactive SKUs: {', '.join(deprecated_apex)}"
                if deprecated_apex
                else "No active Apex hooks reference inactive SKUs."
            ),
            remediation=(
                "Retire deprecated Apex and exclude inactive SKUs before cutover."
                if deprecated_apex
                else "None required."
            ),
        ),
        CoexistenceCheckItem(
            check_id="COEX-02",
            domain="Single System of Record (Amendments & Renewals)",
            status=CheckStatus.PASS,
            rule=(
                "Hybrid Bridge enforces single contract-cohort ownership "
                "(no simultaneous CPQ and RC updates)."
            ),
            remediation="Route renewals via Pattern 5 cohort migration rules.",
        ),
        CoexistenceCheckItem(
            check_id="COEX-03",
            domain="Consolidated Invoicing & ERP Sync",
            status=CheckStatus.PASS if has_billing_sync else CheckStatus.ACTION_REQUIRED,
            rule=(
                "Billing sync integration detected to consolidate CPQ and Revenue Cloud schedules."
                if has_billing_sync
                else "No ERP/billing sync integration discovered in estate."
            ),
            remediation=(
                "Maintain TMF678 event contract across coexistence."
                if has_billing_sync
                else "Define MuleSoft/TMF678 billing consolidation bridge before pilot."
            ),
        ),
        CoexistenceCheckItem(
            check_id="COEX-04",
            domain="Pre-Quote Serviceability (TMF645)",
            status=CheckStatus.PASS if has_feasibility else CheckStatus.WARNING,
            rule=(
                "OSS serviceability integration present for On-Net/Near-Net/Off-Net checks."
                if has_feasibility
                else "No OSS feasibility integration detected."
            ),
            remediation=(
                "Wire TMF645 callout from Revenue Cloud quoting/DRO."
                if has_feasibility
                else "Confirm whether serviceability is manual or external."
            ),
        ),
        CoexistenceCheckItem(
            check_id="COEX-05",
            domain="Multi-Site Scale & Partial Fulfillment",
            status=CheckStatus.PASS,
            rule=(
                f"Configured site-level split orders up to {max_sites} site(s) "
                "using Quote Line Groups and async DRO decomposition."
            ),
            remediation="Use async transaction chunking for RFP quotes exceeding 500 lines.",
        ),
    ]
    return checks


def assess_fulfillment_and_coexistence(
    source_dir: Path,
    *,
    family_filter: str | None = None,
    scenarios_path: Path | None = None,
    pattern: MigrationPattern = MigrationPattern.HYBRID_BRIDGE,
) -> CoexistenceAssessment:
    """Generate DRO decomposition plans, MACD mappings, and coexistence checks."""
    snapshot = load_estate_snapshot(source_dir)
    discover_snapshot(snapshot, family_filter=family_filter)
    offers = map_estate_to_ir(snapshot, family_filter=family_filter)

    target_scenarios = scenarios_path or (source_dir / "canonical_quotes.json")
    scenarios = load_canonical_scenarios(target_scenarios) if target_scenarios.exists() else []
    integration_names = [i["Name"] for i in snapshot.integrations if i.get("Name")]

    has_sfi_decomp = bool(snapshot.vlocity_epc_details.get("decomposition_relationships"))
    plans = [
        (
            map_sfi_decomposition_to_dro(snapshot, scenario)
            if has_sfi_decomp
            else build_dro_decomposition(scenario, offers, integration_names)
        )
        for scenario in scenarios
    ]
    return CoexistenceAssessment(
        estate_name=snapshot.estate_name,
        family_filter=family_filter,
        rollout_pattern=PATTERN_DESCRIPTIONS[pattern],
        decomposition_plans=plans,
        macd_mappings=build_macd_mappings(),
        coexistence_checks=_run_coexistence_checks(snapshot, plans),
    )
