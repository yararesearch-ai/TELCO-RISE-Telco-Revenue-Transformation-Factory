"""Deterministic Target Architecture, TM Forum Open API, and Data Ownership generator."""

from pathlib import Path

from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.discovery.scanner import discover_snapshot
from telco_rise.mapping.cpq_to_ir import map_cpq_to_ir
from telco_rise.schemas.architecture import (
    ArchitectureLayer,
    DataOwnershipRule,
    TargetArchitectureSpec,
    TmfApiMapping,
)
from telco_rise.schemas.estate_graph import NodeKind


def _match_integrations(names: list[str], *keywords: str) -> list[str]:
    matched = [
        name for name in names if any(kw.lower() in name.lower() for kw in keywords)
    ]
    return matched


def generate_architecture_from_snapshot(
    snapshot: EstateSnapshot,
    family_filter: str | None = None,
) -> TargetArchitectureSpec:
    """Generate a TM Forum-aligned TargetArchitectureSpec from an EstateSnapshot."""
    graph = discover_snapshot(snapshot, family_filter=family_filter)
    offers = map_cpq_to_ir(snapshot, family_filter=family_filter)

    offer_skus = [o.sku for o in offers] or ["Commercial Offer"]
    cfs_tags = sorted(
        {
            comp.technical_service_tag
            for o in offers
            for comp in o.child_components
            if comp.technical_service_tag
        }
    )
    integration_names = sorted(
        {n.name for n in graph.nodes if n.kind == NodeKind.INTEGRATION}
        | {integ["Name"] for integ in snapshot.integrations if integ.get("Name")}
    )

    feasibility_ints = _match_integrations(integration_names, "feasibility", "oss", "tmf645")
    billing_ints = _match_integrations(integration_names, "billing", "sap", "erp", "invoice")

    has_vlocity = bool(snapshot.vlocity_epc_catalogs) or any(
        "vlocity" in (p.get("Name", "") + p.get("ProductCode", "")).lower()
        for p in snapshot.products
    )
    if has_vlocity:
        recommended = "Coexist with Salesforce Communications Cloud (Industries EPC/OM)"
        rationale = (
            "Detected Vlocity/Industries catalog footprints; retain TMF-native EPC/OM "
            "and adopt phased Revenue Cloud commercial consolidation."
        )
    else:
        recommended = "Core Salesforce Revenue Cloud (RLM + DRO)"
        rationale = (
            f"Estate uses Salesforce CPQ ({len(offer_skus)} top-level offer(s), "
            f"{len(graph.nodes)} discovered components) without Vlocity EPC lock-in; "
            "target core Revenue Cloud PCM, Pricing Procedures, and DRO integrated via TM Forum."
        )

    tmf_mappings = [
        TmfApiMapping(
            tmf_id="TMF620",
            tmf_name="Product Catalog Management",
            layer=ArchitectureLayer.COMMERCIAL_RC,
            system_owner="Salesforce Revenue Cloud (PCM)",
            source_entities=offer_skus,
            target_capability="PCM Commercial Products, Selling Models & Classifications",
            notes="Commercial offerings stay in PCM; technical CFS/RFS specs stay in OSS.",
        ),
        TmfApiMapping(
            tmf_id="TMF679",
            tmf_name="Product Offering Qualification",
            layer=ArchitectureLayer.COMMERCIAL_RC,
            system_owner="Salesforce Revenue Cloud",
            source_entities=[
                n.name for n in graph.nodes if n.kind == NodeKind.PRODUCT_RULE
            ][:5],
            target_capability="PCM Qualification & Constraint Rules",
            notes="Replaces CPQ Validation/Selection Product Rules.",
        ),
        TmfApiMapping(
            tmf_id="TMF648",
            tmf_name="Quote Management",
            layer=ArchitectureLayer.COMMERCIAL_RC,
            system_owner="Salesforce Revenue Cloud",
            source_entities=[
                n.name for n in graph.nodes if n.kind in (NodeKind.PRICE_RULE, NodeKind.QCP)
            ][:5],
            target_capability="Revenue Cloud Quoting + Pricing Procedures + Context Service",
            notes="Supports multi-site Quote Line Groups and async transaction pricing.",
        ),
        TmfApiMapping(
            tmf_id="TMF651",
            tmf_name="Agreement Management",
            layer=ArchitectureLayer.COMMERCIAL_RC,
            system_owner="Salesforce Revenue Cloud",
            source_entities=["Enterprise MSA / Frame Contracts"],
            target_capability="Revenue Cloud Contracts & Contractual Pricing",
            notes="Retains legacy active contracts in CPQ until renewal under Hybrid Bridge.",
        ),
        TmfApiMapping(
            tmf_id="TMF622",
            tmf_name="Product Ordering",
            layer=ArchitectureLayer.INTEGRATION_ORCHESTRATION,
            system_owner="Salesforce DRO + MuleSoft",
            source_entities=offer_skus,
            target_capability="Dynamic Revenue Orchestrator (Commercial Decomposition)",
            notes="Decomposes commercial orders into site-level CFS fulfillment tasks.",
        ),
        TmfApiMapping(
            tmf_id="TMF637",
            tmf_name="Product Inventory",
            layer=ArchitectureLayer.COMMERCIAL_RC,
            system_owner="Salesforce Revenue Cloud",
            source_entities=["SBQQ__Subscription__c", "Asset"],
            target_capability="Unified Asset / AssetAction / AssetStatePeriod Lifecycle",
            notes="Consolidates CPQ subscriptions and assets for MACD operations.",
        ),
        TmfApiMapping(
            tmf_id="TMF645",
            tmf_name="Service Qualification",
            layer=ArchitectureLayer.OSS_TECHNICAL,
            system_owner="Operator OSS / Network Inventory",
            source_entities=feasibility_ints or ["Pre-Quote Fiber Feasibility"],
            target_capability="On-Net / Near-Net / Off-Net Serviceability Check",
            notes="Invoked during quoting via MuleSoft/TMF645 to drive NRC & carrier tail rates.",
        ),
        TmfApiMapping(
            tmf_id="TMF641",
            tmf_name="Service Ordering",
            layer=ArchitectureLayer.OSS_TECHNICAL,
            system_owner="Operator OSS / Provisioning",
            source_entities=cfs_tags or ["CFS_ACCESS_PROVISIONING"],
            target_capability="DRO -> OSS Technical Fulfillment Handoff",
            notes="Translates commercial bundle options to CFS provisioning orders.",
        ),
        TmfApiMapping(
            tmf_id="TMF678",
            tmf_name="Customer Bill Management",
            layer=ArchitectureLayer.BILLING_USAGE,
            system_owner="External ERP / Telco Billing",
            source_entities=billing_ints or ["SAP / External Billing Platform"],
            target_capability="Commercial Order & Billing Schedule Sync",
            notes="Preserves mature external rating/billing via event-driven sync.",
        ),
    ]

    data_ownership_matrix = [
        DataOwnershipRule(
            domain="Commercial Product Catalog",
            system_of_record="Salesforce Revenue Cloud (new offers) / Legacy CPQ (sunset)",
            coexistence_rule="New launches authored exclusively in PCM; no dual authoring.",
            sync_pattern="TMF620 / Catalog Extract",
        ),
        DataOwnershipRule(
            domain="Active Quotes & Contracts",
            system_of_record="Single-owner per contract cohort (CPQ or Revenue Cloud)",
            coexistence_rule="Existing CPQ contracts migrate on renewal/amendment; no dual-write.",
            sync_pattern="Hybrid Bridge Router + Master Account Sync",
        ),
        DataOwnershipRule(
            domain="Commercial Assets & MACD",
            system_of_record="Salesforce Revenue Cloud (AssetStatePeriod) for migrated cohorts",
            coexistence_rule="Read-only consolidated service view across CPQ and RC assets.",
            sync_pattern="TMF637 / Platform Events",
        ),
        DataOwnershipRule(
            domain="Technical CFS/RFS & Provisioning",
            system_of_record="Operator OSS & Network Inventory",
            coexistence_rule="Revenue Cloud DRO orchestrates commercial tasks only.",
            sync_pattern="MuleSoft + TMF645 / TMF641",
        ),
        DataOwnershipRule(
            domain="High-Volume Usage & Billing",
            system_of_record="Existing Telco OCS / ERP Billing",
            coexistence_rule="Consolidated invoicing fed by commercial schedules.",
            sync_pattern="MuleSoft / Platform Event + TMF678",
        ),
    ]

    primary_sku = offer_skus[0]
    feasibility_label = feasibility_ints[0] if feasibility_ints else "OSS Service Qualification"
    billing_label = billing_ints[0] if billing_ints else "ERP / Billing Platform"

    mermaid_architecture = "\n".join(
        [
            "flowchart TB",
            '    CH["Enterprise Sales · Partner Portal · Digital APIs"]',
            '    subgraph RC["Salesforce Revenue Cloud (Commercial Layer)"]',
            f'        PCM["PCM Catalog ({primary_sku}) · TMF620"]',
            '        PRC["Pricing Procedures & Context · TMF648"]',
            '        AST["Contracts & Assets · TMF651 / TMF637"]',
            '        DRO["Dynamic Revenue Orchestrator · TMF622"]',
            "    end",
            '    INT["MuleSoft & Event Backbone (TM Forum Open APIs)"]',
            '    subgraph OSS["Operator BSS / OSS"]',
            f'        FEAS["{feasibility_label} · TMF645"]',
            '        PROV["Service & Resource Provisioning · TMF641 / TMF638"]',
            f'        BILL["{billing_label} · TMF678"]',
            "    end",
            "    CH --> PCM",
            "    PCM --> PRC --> AST --> DRO",
            "    PRC <--> INT",
            "    DRO <--> INT",
            "    INT <--> FEAS",
            "    INT <--> PROV",
            "    INT <--> BILL",
        ]
    )

    mermaid_sequence = "\n".join(
        [
            "sequenceDiagram",
            "    participant Rep as Enterprise Sales",
            "    participant RC as Revenue Cloud (PCM / Pricing)",
            "    participant DRO as Revenue Cloud DRO",
            f"    participant OSS as {feasibility_label} (TMF645/641)",
            f"    participant ERP as {billing_label} (TMF678)",
            f"    Rep->>RC: Configure {primary_sku} multi-site quote (TMF648)",
            "    RC->>OSS: Check On-Net / Near-Net / Off-Net serviceability (TMF645)",
            "    OSS-->>RC: Return distance & build NRC parameters",
            "    RC-->>Rep: Price quote via Pricing Procedure & Decision Matrix",
            "    Rep->>DRO: Submit commercial order (TMF622)",
            "    DRO->>OSS: Decompose to CFS provisioning tasks (TMF641)",
            "    OSS-->>DRO: Confirm service activation",
            "    DRO->>RC: Create Asset / AssetStatePeriod (TMF637)",
            "    DRO->>ERP: Publish billing schedule & invoice trigger (TMF678)",
        ]
    )

    decisions = [
        f"Adopt {recommended} for {family_filter or 'all discovered families'}.",
        "Use Hybrid Bridge Migration: new offers and renewals land in Revenue Cloud; "
        "active CPQ contracts stay single-mastered until renewal.",
        "Keep high-volume network rating, mediation, and CFS/RFS inventory in operator OSS/OCS.",
        "Enforce deterministic equivalence sign-off (`rise assure`) prior to cohort cutover.",
    ]

    return TargetArchitectureSpec(
        estate_name=snapshot.estate_name,
        family_filter=family_filter,
        recommended_platform=recommended,
        platform_rationale=rationale,
        tmf_mappings=tmf_mappings,
        data_ownership_matrix=data_ownership_matrix,
        mermaid_architecture=mermaid_architecture,
        mermaid_sequence=mermaid_sequence,
        architecture_decisions=decisions,
    )


def generate_target_architecture(
    source_dir: Path,
    family_filter: str | None = None,
) -> TargetArchitectureSpec:
    """Load an EstateSnapshot directory and produce its TargetArchitectureSpec."""
    snapshot = load_estate_snapshot(source_dir)
    return generate_architecture_from_snapshot(snapshot, family_filter=family_filter)


def render_architecture_markdown(spec: TargetArchitectureSpec) -> str:
    """Render an executive-ready Markdown architecture blueprint."""
    lines = [
        f"# RISE Architect - Target Architecture Blueprint ({spec.estate_name})",
        "",
        f"- **Scope:** {spec.family_filter or 'Full estate'}",
        f"- **Recommended Platform:** {spec.recommended_platform}",
        f"- **Rollout Pattern:** {spec.rollout_pattern}",
        f"- **Platform Rationale:** {spec.platform_rationale}",
        "",
        "## Target Reference Architecture",
        "",
        "```mermaid",
        spec.mermaid_architecture,
        "```",
        "",
        "## TM Forum Open API Mapping",
        "",
        "| TMF API | Name | System Owner | Source Entities | Target Capability |",
        "|---|---|---|---|---|",
    ]
    for item in spec.tmf_mappings:
        sources = ", ".join(item.source_entities) if item.source_entities else "-"
        lines.append(
            f"| `{item.tmf_id}` | {item.tmf_name} | {item.system_owner} | "
            f"{sources} | {item.target_capability} |"
        )

    lines.extend(
        [
            "",
            "## Hybrid Bridge Data Ownership Matrix",
            "",
            "| Domain | System of Record | Coexistence Rule | Sync Pattern |",
            "|---|---|---|---|",
        ]
    )
    for rule in spec.data_ownership_matrix:
        lines.append(
            f"| {rule.domain} | {rule.system_of_record} | "
            f"{rule.coexistence_rule} | {rule.sync_pattern} |"
        )

    lines.extend(
        [
            "",
            "## Quote-to-Order Sequence",
            "",
            "```mermaid",
            spec.mermaid_sequence,
            "```",
            "",
            "## Key Architecture Decisions",
            "",
        ]
    )
    for dec in spec.architecture_decisions:
        lines.append(f"- {dec}")

    return "\n".join(lines) + "\n"
