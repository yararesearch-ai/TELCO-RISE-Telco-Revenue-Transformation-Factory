"""Digital Migration Twin aggregating discovery, mapping, assurance, and coexistence."""

from collections import Counter
from pathlib import Path

from telco_rise.architect import generate_target_architecture
from telco_rise.discovery import discover_estate
from telco_rise.equivalence import run_assurance_suite
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.mapping import build_mapping_plan
from telco_rise.reconciliation import reconcile_contracts_and_billing
from telco_rise.registry import MigrationRegistry
from telco_rise.schemas.equivalence import EquivalenceStatus
from telco_rise.schemas.fulfillment import CheckStatus
from telco_rise.schemas.innovation import DigitalMigrationTwin


def build_digital_migration_twin(
    source_dir: Path,
    *,
    family_filter: str | None = None,
    db_path: Path | None = None,
) -> DigitalMigrationTwin:
    """Assemble a unified Digital Migration Twin across all TELCO RISE studios."""
    graph = discover_estate(source_dir, family_filter=family_filter)
    mapping = build_mapping_plan(source_dir, family_filter=family_filter)
    arch = generate_target_architecture(source_dir, family_filter=family_filter)
    coex = assess_fulfillment_and_coexistence(source_dir, family_filter=family_filter)

    approved_ids: set[str] = set()
    state_counts: dict[str, int] = {}
    if db_path and db_path.exists():
        reg = MigrationRegistry(db_path)
        approved_ids = reg.approved_proposal_ids()
        state_counts = dict(sorted(Counter(r.state.value for r in reg.list_records()).items()))

    scenarios_file = source_dir / "canonical_quotes.json"
    if scenarios_file.exists():
        assurance = run_assurance_suite(source_dir, approved_proposal_ids=approved_ids)
        eq_total = len(assurance.outcomes)
        eq_matched = sum(
            1
            for o in assurance.outcomes
            if o.report.status in (EquivalenceStatus.MATCHED, EquivalenceStatus.WITHIN_TOLERANCE)
        )
    else:
        eq_total = 0
        eq_matched = 0

    contracts_file = source_dir / "contracts_and_assets.json"
    if contracts_file.exists():
        recon = reconcile_contracts_and_billing(source_dir)
        rec_ok = recon.active_migrate_count + recon.renewal_cohort_count
        rec_var = recon.variance_count
    else:
        rec_ok = 0
        rec_var = 0

    coex_warnings = [
        f"{c.check_id}: {c.rule}"
        for c in coex.coexistence_checks
        if c.status != CheckStatus.PASS
    ]

    blockers: list[str] = []
    if eq_total > eq_matched:
        blockers.append(
            f"{eq_total - eq_matched} canonical quote scenario(s) require QCP approval/sign-off."
        )
    if rec_var > 0:
        blockers.append(
            f"{rec_var} contract(s) on billing variance hold require financial reconciliation."
        )
    if coex_warnings:
        blockers.append(f"{len(coex_warnings)} coexistence warning(s) to resolve before cutover.")

    # Deterministic weighted readiness (40 discovery/map + 30 equiv + 20 recon + 10 coex)
    eq_score = int(round((eq_matched / eq_total) * 30)) if eq_total else 30
    recon_total = rec_ok + rec_var
    recon_score = int(round((rec_ok / recon_total) * 20)) if recon_total else 20
    coex_score = 10 if not coex_warnings else 5
    readiness = min(100, 40 + eq_score + recon_score + coex_score)

    return DigitalMigrationTwin(
        estate_name=graph.estate_name,
        family_filter=family_filter,
        recommended_platform=arch.recommended_platform,
        rollout_pattern=arch.rollout_pattern,
        total_discovered_components=graph.summary.total_nodes,
        disposition_breakdown=graph.summary.counts_by_disposition,
        mapped_offers_count=len(mapping.offers),
        registry_state_counts=state_counts,
        approved_proposals=sorted(approved_ids),
        equivalence_scenarios_total=eq_total,
        equivalence_matched_count=eq_matched,
        reconciled_contracts_count=rec_ok,
        variance_contracts_count=rec_var,
        coexistence_warnings=coex_warnings,
        tm_forum_apis_covered=[m.tmf_id for m in arch.tmf_mappings],
        readiness_score_pct=readiness,
        signoff_blockers=blockers,
    )


def render_twin_markdown(twin: DigitalMigrationTwin) -> str:
    """Render an executive Digital Migration Twin dossier in Markdown."""
    lines = [
        f"# Digital Migration Twin - {twin.estate_name}",
        "",
        f"- **Generated:** {twin.generated_at.isoformat()}",
        f"- **Scope:** {twin.family_filter or 'Full estate'}",
        f"- **Recommended Platform:** {twin.recommended_platform}",
        f"- **Rollout Pattern:** {twin.rollout_pattern}",
        f"- **Cutover Readiness Score:** {twin.readiness_score_pct}%",
        "",
        "## Evidence Summary",
        "",
        f"- **Discovered Components:** {twin.total_discovered_components}",
        f"- **Mapped Offers:** {twin.mapped_offers_count}",
        (
            f"- **Equivalence Parity:** {twin.equivalence_matched_count}/"
            f"{twin.equivalence_scenarios_total}"
        ),
        f"- **Reconciled Contracts:** {twin.reconciled_contracts_count} "
        f"(Variances: {twin.variance_contracts_count})",
        f"- **TM Forum APIs Covered:** {', '.join(twin.tm_forum_apis_covered)}",
        "",
        "## Sign-Off Blockers",
        "",
    ]
    if twin.signoff_blockers:
        lines.extend(f"- {b}" for b in twin.signoff_blockers)
    else:
        lines.append("- None - ready for controlled sandbox cutover.")
    return "\n".join(lines) + "\n"
