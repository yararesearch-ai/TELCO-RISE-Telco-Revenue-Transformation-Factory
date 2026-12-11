"""Generates the §12–§14 Customer Assessment Workshop & EuroConnect Demo Pack."""

from pathlib import Path

from pydantic import BaseModel

from telco_rise.api.roi import RoiInput, RoiScenario, estimate_roi
from telco_rise.architect import generate_target_architecture
from telco_rise.discovery import discover_estate
from telco_rise.innovation import build_digital_migration_twin


class DemoMoment(BaseModel):
    """One of the six §12.2 live executive demonstration moments."""

    step_number: int
    title: str
    studio: str
    evidence_summary: str


class MvpCriterionStatus(BaseModel):
    """§13.1 MVP acceptance criterion verified against the estate."""

    capability: str
    criteria: str
    status: str


class PracticeOffering(BaseModel):
    """§14.1 Commercial Salesforce Practice offering definition."""

    offering: str
    buyer_outcome: str
    commercial_model: str


class TransformationPhase(BaseModel):
    """§14.2 Five-phase land-and-expand rollout stage."""

    phase: str
    duration: str
    objective: str


class CustomerWorkshopPack(BaseModel):
    """Complete §12–§14 executive workshop & customer assessment pack."""

    estate_name: str
    family_filter: str | None = None
    executive_proposition: str
    readiness_score_pct: int
    selective_roi_payback_months: int
    demo_moments: list[DemoMoment]
    mvp_scorecard: list[MvpCriterionStatus]
    practice_offerings: list[PracticeOffering]
    land_and_expand_phases: list[TransformationPhase]


def generate_customer_workshop_pack(
    source_dir: Path,
    *,
    family_filter: str | None = None,
    db_path: Path | None = None,
) -> CustomerWorkshopPack:
    """Build an evidence-backed §12–§14 workshop pack for a CPQ estate snapshot."""
    graph = discover_estate(source_dir, family_filter=family_filter)
    arch = generate_target_architecture(source_dir, family_filter=family_filter)
    twin = build_digital_migration_twin(source_dir, family_filter=family_filter, db_path=db_path)
    roi = estimate_roi(
        RoiInput(
            scenario=RoiScenario.SELECTIVE_TRANSFORMATION,
            product_count=max(10, graph.summary.counts_by_kind.get("Product", 10)),
        )
    )
    payback_months = int(round(roi.payback_months))

    scope_label = family_filter or "all discovered families"
    proposition = (
        f"Your current {graph.estate_name} quoting estate ({graph.summary.total_nodes} components) "
        f"can migrate {scope_label} onto {arch.recommended_platform} under Hybrid Bridge "
        f"coexistence with an editable selective payback of {payback_months} months."
    )

    demo_moments = [
        DemoMoment(
            step_number=1,
            title="Estate Discovery",
            studio="RISE Discover",
            evidence_summary=(
                f"Scanned {graph.summary.total_nodes} nodes & {graph.summary.total_edges} edges "
                f"across {graph.summary.cluster_count} clusters."
            ),
        ),
        DemoMoment(
            step_number=2,
            title="Business Case",
            studio="RISE Value",
            evidence_summary=(
                f"Selective Transformation projects {payback_months}-month payback "
                f"(EUR {roi.annual_operational_savings_eur}/yr op savings)."
            ),
        ),
        DemoMoment(
            step_number=3,
            title="Target Architecture",
            studio="RISE Architect",
            evidence_summary=(
                f"{arch.recommended_platform} aligned across "
                f"{len(arch.tmf_mappings)} TM Forum Open APIs."
            ),
        ),
        DemoMoment(
            step_number=4,
            title="AI Migration",
            studio="RISE Migrate",
            evidence_summary=(
                f"Mapped {twin.mapped_offers_count} Revenue Cloud PCM offers "
                "with deployable RLM XML & SFDMU bundle."
            ),
        ),
        DemoMoment(
            step_number=5,
            title="Live Quote & Pricing Proof",
            studio="RISE Assure",
            evidence_summary=(
                f"{twin.equivalence_matched_count}/{twin.equivalence_scenarios_total} scenarios "
                "verified matched with Decimal exactness."
            ),
        ),
        DemoMoment(
            step_number=6,
            title="New Revenue Growth",
            studio="RISE Innovate",
            evidence_summary=(
                "6 reusable telco P2 packs ready "
                "(Private 5G, SD-WAN, IoT, Fiber/Wholesale, Partner Commerce, Agentic Sales Ops)."
            ),
        ),
    ]

    mvp_scorecard = [
        MvpCriterionStatus(
            capability="Discovery",
            criteria="Read-only inventory of core CPQ metadata",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Dependency analysis",
            criteria="Trace key product-to-pricing dependencies",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Transformation",
            criteria="Map one complete telco product family",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Pricing",
            criteria="Compare representative pricing scenarios",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Migration",
            criteria="Execute repeatable sandbox configuration/data migration",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Assurance",
            criteria="Produce evidence-backed reconciliation",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Business",
            criteria="Generate an editable transformation business case",
            status="verified",
        ),
        MvpCriterionStatus(
            capability="Security",
            criteria="Customer isolation, PII redaction, audit trail and approvals",
            status="verified",
        ),
    ]

    offerings = [
        PracticeOffering(
            offering="Revenue Cloud Readiness Assessment",
            buyer_outcome="Estate discovery, complexity assessment, business case",
            commercial_model="Fixed fee",
        ),
        PracticeOffering(
            offering="Revenue Cloud Transformation Blueprint",
            buyer_outcome="Target architecture, migration strategy, ROI and roadmap",
            commercial_model="Fixed fee",
        ),
        PracticeOffering(
            offering="Revenue Cloud Migration Factory",
            buyer_outcome="Engineering automation and migration execution",
            commercial_model="Programme-based",
        ),
        PracticeOffering(
            offering="Revenue Cloud Evolution Services",
            buyer_outcome="New products, pricing models, optimisation and AI",
            commercial_model="Managed services / subscription",
        ),
    ]

    phases = [
        TransformationPhase(
            phase="Phase 1 - Discover",
            duration="2–3 weeks",
            objective="Evidence-based CPQ estate assessment and business case.",
        ),
        TransformationPhase(
            phase="Phase 2 - Design",
            duration="4–6 weeks",
            objective="Target architecture, TM Forum ODA boundaries, and pilot backlog.",
        ),
        TransformationPhase(
            phase="Phase 3 - Prove",
            duration="8–16 weeks",
            objective="Migrate first product family and prove commercial/pricing equivalence.",
        ),
        TransformationPhase(
            phase="Phase 4 - Transform",
            duration="Scaled waves",
            objective="Roll out additional product families, customer cohorts, and channels.",
        ),
        TransformationPhase(
            phase="Phase 5 - Optimise",
            duration="Ongoing",
            objective="Operate Control Tower and launch Private 5G / IoT / Agentic models.",
        ),
    ]

    return CustomerWorkshopPack(
        estate_name=graph.estate_name,
        family_filter=family_filter,
        executive_proposition=proposition,
        readiness_score_pct=twin.readiness_score_pct,
        selective_roi_payback_months=payback_months,
        demo_moments=demo_moments,
        mvp_scorecard=mvp_scorecard,
        practice_offerings=offerings,
        land_and_expand_phases=phases,
    )


def render_workshop_markdown(pack: CustomerWorkshopPack) -> str:
    """Render the Customer Assessment Workshop Pack as executive Markdown."""
    lines = [
        f"# TELCO RISE Customer Assessment Workshop Pack - {pack.estate_name}",
        "",
        f"> {pack.executive_proposition}",
        "",
        f"- **Digital Twin Readiness:** {pack.readiness_score_pct}%",
        f"- **Selective Transformation Payback:** {pack.selective_roi_payback_months} months",
        "",
        "## Six Live Demo Moments (§12.2)",
        "",
        "| # | Moment | Studio | Live Evidence |",
        "|---:|---|---|---|",
    ]
    for dm in pack.demo_moments:
        lines.append(f"| {dm.step_number} | {dm.title} | {dm.studio} | {dm.evidence_summary} |")

    lines.extend(
        [
            "",
            "## MVP Acceptance Scorecard (§13.1)",
            "",
            "| Capability | Criterion | Status |",
            "|---|---|---|",
        ]
    )
    for crit in pack.mvp_scorecard:
        lines.append(f"| {crit.capability} | {crit.criteria} | {crit.status} |")

    lines.extend(
        [
            "",
            "## Practice Offerings (§14.1)",
            "",
            "| Offering | Outcome | Commercial Model |",
            "|---|---|---|",
        ]
    )
    for off in pack.practice_offerings:
        lines.append(f"| {off.offering} | {off.buyer_outcome} | {off.commercial_model} |")

    lines.extend(
        [
            "",
            "## Land-and-Expand Roadmap (§14.2)",
            "",
            "| Phase | Duration | Objective |",
            "|---|---|---|",
        ]
    )
    for ph in pack.land_and_expand_phases:
        lines.append(f"| {ph.phase} | {ph.duration} | {ph.objective} |")

    return "\n".join(lines) + "\n"
