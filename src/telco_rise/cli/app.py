"""Repo-owned `rise` CLI wrapping TELCO RISE core services."""

import json
import os
import shutil
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from telco_rise import __version__
from telco_rise.agents import run_agent_workforce
from telco_rise.architect import (
    generate_bss_bridge_contracts,
    generate_target_architecture,
    render_architecture_markdown,
)
from telco_rise.connectors import (
    SalesforceCLIConnector,
    SalesforceCLIError,
    SfiExtractor,
    write_snapshot_dir,
)
from telco_rise.deployment import (
    DEFAULT_BUNDLE_DIR,
    SFDMUError,
    execute_sfdmu_bundle,
    generate_sfdmu_bundle,
)
from telco_rise.discovery import (
    discover_estate,
    discover_snapshot,
    load_estate_snapshot,
    render_html_graph,
    render_markdown_report,
)
from telco_rise.equivalence import (
    AssuranceRunResult,
    LiveDualOrgRunner,
    LiveOrgEquivalenceError,
    evaluate_telecom_scenario_library,
    load_canonical_scenarios,
    run_assurance_suite,
)
from telco_rise.fulfillment import assess_fulfillment_and_coexistence
from telco_rise.innovation import (
    build_digital_migration_twin,
    get_innovation_pack,
    list_innovation_packs,
    render_twin_markdown,
)
from telco_rise.mapping import (
    build_mapping_plan,
    consolidate_multi_org_estates,
    ingest_rate_card_csv,
)
from telco_rise.metadata_gen import generate_rlm_metadata_package
from telco_rise.modernisation import assess_sfi_managed_to_core_runtime
from telco_rise.reconciliation import reconcile_contracts_and_billing
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.equivalence import EquivalenceStatus
from telco_rise.schemas.fulfillment import CheckStatus, MigrationPattern
from telco_rise.schemas.reconciliation import ReconciliationStatus
from telco_rise.schemas.registry import MigrationState
from telco_rise.workshop import generate_customer_workshop_pack, render_workshop_markdown

app = typer.Typer(
    name="rise",
    help="TELCO RISE - AI-led Salesforce CPQ to Revenue Cloud transformation factory.",
    no_args_is_help=True,
)
console = Console()


def _write_output(path: Path | None, content: str) -> None:
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


@app.command()
def info() -> None:
    """Show TELCO RISE version and active architecture baseline."""
    console.print(f"[bold]TELCO RISE[/bold] v{__version__} (Python core + open Skills/MCP)")


@app.command()
def discover(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the read-only CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    org: Annotated[
        str | None,
        typer.Option(
            "--org",
            help="Read-only Salesforce CLI org alias (`sf`) to query instead of a local directory.",
        ),
    ] = None,
    source_type: Annotated[
        str,
        typer.Option(
            "--source-type",
            help="Source org extractor type when using --org (`cpq` or `sfi`).",
        ),
    ] = "cpq",
    export_snapshot: Annotated[
        Path | None,
        typer.Option(
            "--export-snapshot",
            help="When using --org, save the redacted CPQ snapshot JSON files here.",
        ),
    ] = None,
    family: Annotated[
        str | None,
        typer.Option(
            "--family",
            "-f",
            help="Optional product family filter (e.g. 'Enterprise Connectivity').",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Write the full EstateGraph JSON to this path.",
        ),
    ] = None,
    report: Annotated[
        Path | None,
        typer.Option(
            "--report",
            "-r",
            help="Write a Markdown executive assessment report to this path.",
        ),
    ] = None,
    html_out: Annotated[
        Path | None,
        typer.Option(
            "--html",
            help="Write a self-contained interactive HTML dependency graph to this path.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Print the EstateGraph JSON to stdout instead of formatted tables.",
        ),
    ] = False,
) -> None:
    """Scan a CPQ snapshot or live `sf` org and build its dependency graph."""
    try:
        if org:
            if source_type.lower() == "sfi":
                snapshot = SfiExtractor().extract_sfi_snapshot(org)
            else:
                snapshot = SalesforceCLIConnector().extract_snapshot(org)
            if export_snapshot:
                write_snapshot_dir(snapshot, export_snapshot)
            graph = discover_snapshot(snapshot, family_filter=family)
        else:
            graph = discover_estate(source_dir=source_dir, family_filter=family)
    except (FileNotFoundError, NotADirectoryError, SalesforceCLIError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = graph.model_dump_json(indent=2)
    _write_output(output, json_payload)
    if report:
        _write_output(report, render_markdown_report(graph))
    if html_out:
        _write_output(html_out, render_html_graph(graph))

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Discover[/bold cyan] - {graph.estate_name}")
    if graph.family_filter:
        console.print(f"Filter: [bold]{graph.family_filter}[/bold]")
    console.print(
        f"Nodes: [bold]{graph.summary.total_nodes}[/bold] | "
        f"Edges: [bold]{graph.summary.total_edges}[/bold] | "
        f"Clusters: [bold]{graph.summary.cluster_count}[/bold] | "
        f"Avg Complexity: [bold]{graph.summary.average_complexity}/100[/bold]\n"
    )

    disp_table = Table(title="Migration Disposition Summary")
    disp_table.add_column("Disposition", style="bold")
    disp_table.add_column("Count", justify="right")
    for disp, count in graph.summary.counts_by_disposition.items():
        disp_table.add_row(disp, str(count))
    console.print(disp_table)

    hotspots = Table(title="Top Complexity Hotspots & Target Capabilities")
    hotspots.add_column("Component", style="cyan")
    hotspots.add_column("Type")
    hotspots.add_column("Score", justify="right")
    hotspots.add_column("Disposition")
    hotspots.add_column("Target Revenue Cloud Capability")
    for node in graph.nodes[:8]:
        hotspots.add_row(
            node.name,
            node.kind.value,
            str(node.complexity_score),
            node.disposition.value,
            node.target_rc_capability,
        )
    console.print(hotspots)

    if output:
        console.print(f"\nSaved EstateGraph JSON -> [green]{output}[/green]")
    if report:
        console.print(f"Saved Markdown report -> [green]{report}[/green]")
    if html_out:
        console.print(f"Saved interactive HTML graph -> [green]{html_out}[/green]")
    if export_snapshot:
        console.print(f"Saved redacted snapshot -> [green]{export_snapshot}[/green]")


@app.command("map")
def map_catalog(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the read-only CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option(
            "--family",
            "-f",
            help="Optional product family filter (e.g. 'Enterprise Connectivity').",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Write the TelcoOfferIR and Revenue Cloud mapping plan JSON to this path.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Print the mapping plan JSON to stdout instead of formatted tables.",
        ),
    ] = False,
) -> None:
    """Transform a CPQ snapshot into TelcoOfferIR and proposed Revenue Cloud PCM artifacts."""
    try:
        plan = build_mapping_plan(source_dir=source_dir, family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = plan.model_dump_json(indent=2)
    _write_output(output, json_payload)

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Map[/bold cyan] - {plan.estate_name}")
    if plan.family_filter:
        console.print(f"Filter: [bold]{plan.family_filter}[/bold]")
    console.print(
        f"Offers: [bold]{len(plan.offers)}[/bold] | "
        f"PCM Products: [bold]{len(plan.pcm_products)}[/bold] | "
        f"Attributes: [bold]{len(plan.attribute_definitions)}[/bold] | "
        f"Pricing Rules: [bold]{len(plan.pricing_procedures)}[/bold] | "
        f"Human Reviews: [bold]{len(plan.human_review_items)}[/bold]\n"
    )

    offers_table = Table(title="Mapped Telco Offers -> Revenue Cloud PCM")
    offers_table.add_column("SKU", style="cyan")
    offers_table.add_column("Name")
    offers_table.add_column("Family")
    offers_table.add_column("Children", justify="right")
    offers_table.add_column("Rules", justify="right")
    offers_table.add_column("Base Price", justify="right")
    for offer in plan.offers:
        sm = offer.selling_models[0]
        offers_table.add_row(
            offer.sku,
            offer.name,
            offer.product_family,
            str(len(offer.child_components)),
            str(len(offer.pricing_rules)),
            f"{sm.base_price} {sm.currency}",
        )
    console.print(offers_table)

    if plan.human_review_items:
        review_table = Table(title="Human-Guided Redesign Proposals Required")
        review_table.add_column("Rule ID", style="yellow")
        review_table.add_column("Name")
        review_table.add_column("Target Mechanism")
        for item in plan.human_review_items:
            review_table.add_row(item.rule_id, item.name, item.target_mechanism)
        console.print(review_table)

    if output:
        console.print(f"\nSaved mapping plan JSON -> [green]{output}[/green]")


@app.command()
def assure(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    scenarios: Annotated[
        Path | None,
        typer.Option(
            "--scenarios",
            "-s",
            help=(
                "Optional canonical_quotes.json path "
                "(defaults to <source_dir>/canonical_quotes.json)."
            ),
        ),
    ] = None,
    tolerance: Annotated[
        str,
        typer.Option(
            "--tolerance",
            "-t",
            help="Allowed absolute currency delta before failing equivalence.",
        ),
    ] = "0.01",
    apply_proposals: Annotated[
        bool,
        typer.Option(
            "--apply-proposals",
            help="Include architect-approved QCP proposals (`a0QEC0000001001`) in Target RC.",
        ),
    ] = False,
    db_path: Annotated[
        Path | None,
        typer.Option(
            "--db",
            help="Optional Migration Registry SQLite DB path to load approved proposals from.",
        ),
    ] = None,
    source_org: Annotated[
        str | None,
        typer.Option("--source-org", help="Live Source CPQ org alias for dual-org equivalence."),
    ] = None,
    target_org: Annotated[
        str | None,
        typer.Option("--target-org", help="Live Target RLM org alias for dual-org equivalence."),
    ] = None,
    library: Annotated[
        bool,
        typer.Option("--library", help="Run the full 33-scenario §7.2 Telecom Scenario Library."),
    ] = False,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Write the AssuranceRunResult JSON evidence bundle to this path.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option(
            "--json",
            help="Print the AssuranceRunResult JSON to stdout.",
        ),
    ] = False,
) -> None:
    """Run canonical quote scenarios and compare Source CPQ vs. Target Revenue Cloud."""
    try:
        tol_decimal = Decimal(tolerance)
    except InvalidOperation as exc:
        typer.secho(f"Error: Invalid tolerance '{tolerance}'", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if library:
        lib_report = evaluate_telecom_scenario_library(source_dir, db_path=db_path)
        json_payload = lib_report.model_dump_json(indent=2)
        _write_output(output, json_payload)
        if as_json:
            typer.echo(json_payload)
            return
        console.print(
            f"\n[bold cyan]RISE Assure - Telecom Scenario Library[/bold cyan] "
            f"({lib_report.verified_count}/{lib_report.total_scenarios} verified)"
        )
        lib_table = Table(title="33-Scenario Library (§7.2)")
        lib_table.add_column("ID", style="cyan")
        lib_table.add_column("Category")
        lib_table.add_column("Scenario")
        lib_table.add_column("Status")
        for item in lib_report.outcomes:
            style = "green" if item.status == "verified" else "yellow"
            lib_table.add_row(
                item.scenario_id,
                item.category,
                item.name,
                f"[{style}]{item.status}[/{style}]",
            )
        console.print(lib_table)
        return

    approved: set[str] = {"a0QEC0000001001"} if apply_proposals else set()
    if db_path and db_path.exists():
        approved.update(MigrationRegistry(db_path).approved_proposal_ids())
    try:
        if source_org and target_org:
            target_scenarios = scenarios or (source_dir / "canonical_quotes.json")
            live_runner = LiveDualOrgRunner()
            outcomes = [
                live_runner.evaluate_live_scenario(
                    scen,
                    source_org=source_org,
                    target_org=target_org,
                    tolerance_amount=tol_decimal,
                )
                for scen in load_canonical_scenarios(target_scenarios)
            ]
            result = AssuranceRunResult(
                estate_name=f"{source_org} -> {target_org}",
                approved_proposal_ids=sorted(approved),
                outcomes=outcomes,
            )
        else:
            result = run_assurance_suite(
                source_dir=source_dir,
                scenarios_path=scenarios,
                tolerance_amount=tol_decimal,
                approved_proposal_ids=approved,
            )
    except (FileNotFoundError, NotADirectoryError, ValueError, LiveOrgEquivalenceError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = result.model_dump_json(indent=2)
    _write_output(output, json_payload)

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Assure[/bold cyan] - {result.estate_name}")
    console.print(
        f"Approved QCP Proposals: "
        f"[bold]{', '.join(result.approved_proposal_ids) or 'None (baseline)'}[/bold]\n"
    )

    eq_table = Table(title="Revenue Equivalence Results (Source CPQ vs. Target Revenue Cloud)")
    eq_table.add_column("Scenario", style="cyan")
    eq_table.add_column("CPQ MRC", justify="right")
    eq_table.add_column("RC MRC", justify="right")
    eq_table.add_column("CPQ NRC", justify="right")
    eq_table.add_column("RC NRC", justify="right")
    eq_table.add_column("TCV Delta", justify="right")
    eq_table.add_column("Status")

    for outcome in result.outcomes:
        status = outcome.report.status
        style = "green" if status == EquivalenceStatus.MATCHED else "yellow"
        eq_table.add_row(
            f"{outcome.scenario_id}: {outcome.scenario_name}",
            str(outcome.source_snapshot.total_mrc),
            str(outcome.target_snapshot.total_mrc),
            str(outcome.source_snapshot.total_nrc),
            str(outcome.target_snapshot.total_nrc),
            str(outcome.report.tcv_delta),
            f"[{style}]{status.value}[/{style}]",
        )
    console.print(eq_table)

    if output:
        console.print(f"\nSaved assurance evidence JSON -> [green]{output}[/green]")


@app.command("sync")
def sync_registry(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    db_path: Annotated[
        Path,
        typer.Option("--db", help="Migration Registry SQLite database path."),
    ] = DEFAULT_REGISTRY_PATH,
) -> None:
    """Discover and map a CPQ snapshot and sync entities into the Migration Registry."""
    try:
        graph = discover_estate(source_dir=source_dir, family_filter=family)
        plan = build_mapping_plan(source_dir=source_dir, family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    registry = MigrationRegistry(db_path)
    registry.sync_from_graph(graph)
    records = registry.sync_from_mapping(plan)
    awaiting = [r for r in records if r.state == MigrationState.AWAITING_APPROVAL]

    console.print(
        f"[bold cyan]RISE Registry Synced[/bold cyan] -> [green]{db_path}[/green] "
        f"({len(records)} entities, {len(awaiting)} awaiting approval)"
    )


@app.command("status")
def registry_status(
    state: Annotated[
        MigrationState | None,
        typer.Option("--state", "-s", help="Filter entities by migration state."),
    ] = None,
    db_path: Annotated[
        Path,
        typer.Option("--db", help="Migration Registry SQLite database path."),
    ] = DEFAULT_REGISTRY_PATH,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print registry records JSON to stdout."),
    ] = False,
) -> None:
    """Inspect Migration Registry lifecycle states and pending approvals."""
    registry = MigrationRegistry(db_path)
    records = registry.list_records(state=state)
    if as_json:
        typer.echo(
            "[" + ", ".join(rec.model_dump_json() for rec in records) + "]"
        )
        return

    table = Table(title=f"Migration Control Plane Registry ({db_path})")
    table.add_column("Entity ID", style="cyan")
    table.add_column("Source ID")
    table.add_column("Kind")
    table.add_column("Name")
    table.add_column("State")
    table.add_column("Approved By")
    for rec in records:
        table.add_row(
            rec.entity_id,
            rec.source_id,
            rec.entity_kind,
            rec.name,
            rec.state.value,
            rec.approved_by or "-",
        )
    console.print(table)


@app.command()
def approve(
    entity_id: Annotated[
        str,
        typer.Argument(help="Entity ID (e.g. `qcp:a0QEC0000001001`) or Source ID."),
    ],
    by: Annotated[
        str,
        typer.Option("--by", help="Approver identifier recorded in the audit log."),
    ] = "lead-architect",
    comment: Annotated[
        str,
        typer.Option("--comment", "-c", help="Approval rationale."),
    ] = "Approved for Target Revenue Cloud",
    db_path: Annotated[
        Path,
        typer.Option("--db", help="Migration Registry SQLite database path."),
    ] = DEFAULT_REGISTRY_PATH,
) -> None:
    """Approve a human-guided redesign proposal or entity in the Migration Registry."""
    registry = MigrationRegistry(db_path)
    try:
        rec = registry.approve(entity_id, actor=by, comment=comment)
    except KeyError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    console.print(
        f"[green]Approved[/green] [bold]{rec.entity_id}[/bold] ({rec.name}) "
        f"by [cyan]{rec.approved_by}[/cyan]"
    )


@app.command()
def architect(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write TargetArchitectureSpec JSON here."),
    ] = None,
    report: Annotated[
        Path | None,
        typer.Option("--report", "-r", help="Write Markdown architecture blueprint here."),
    ] = None,
    bridge_dir: Annotated[
        Path | None,
        typer.Option(
            "--bridge-dir",
            help="Emit full TMF620-TMF679 BSS Bridge OpenAPI/RAML/MuleSoft contracts here.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print TargetArchitectureSpec JSON to stdout."),
    ] = False,
) -> None:
    """Generate a TM Forum-aligned Target Architecture and Data Ownership Matrix."""
    try:
        spec = generate_target_architecture(source_dir=source_dir, family_filter=family)
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = spec.model_dump_json(indent=2)
    _write_output(output, json_payload)
    if report:
        _write_output(report, render_architecture_markdown(spec))
    if bridge_dir:
        bridge = generate_bss_bridge_contracts(spec.estate_name, bridge_dir)
        console.print(
            f"[green]BSS Bridge Contracts emitted[/green] -> {bridge_dir} "
            f"({len(bridge.covered_tmf_apis)} TM Forum APIs)"
        )

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Architect[/bold cyan] - {spec.estate_name}")
    console.print(f"Platform: [bold green]{spec.recommended_platform}[/bold green]")
    console.print(f"Rollout: [bold]{spec.rollout_pattern}[/bold]\n")

    tmf_table = Table(title="TM Forum Open API Mapping")
    tmf_table.add_column("TMF API", style="cyan")
    tmf_table.add_column("Name")
    tmf_table.add_column("System Owner")
    tmf_table.add_column("Target Capability")
    for item in spec.tmf_mappings:
        tmf_table.add_row(item.tmf_id, item.tmf_name, item.system_owner, item.target_capability)
    console.print(tmf_table)

    if output:
        console.print(f"\nSaved architecture JSON -> [green]{output}[/green]")
    if report:
        console.print(f"Saved architecture Markdown -> [green]{report}[/green]")


@app.command()
def package(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    output_dir: Annotated[
        Path,
        typer.Option("--output-dir", "-o", help="Directory to write SFDMU CSVs and export.json."),
    ] = DEFAULT_BUNDLE_DIR,
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    db_path: Annotated[
        Path | None,
        typer.Option("--db", help="Optional Migration Registry DB to check gated approvals."),
    ] = DEFAULT_REGISTRY_PATH,
    with_metadata: Annotated[
        bool,
        typer.Option(
            "--with-metadata",
            help="Also emit deployable ExpressionSet/DecisionMatrix XML & OpenAPI contracts.",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print SfdmuDataPlan JSON to stdout."),
    ] = False,
) -> None:
    """Generate an ordered SFDMU PCM migration bundle and deployment runbook."""
    try:
        plan = generate_sfdmu_bundle(
            source_dir=source_dir,
            output_dir=output_dir,
            family_filter=family,
            db_path=db_path,
        )
        meta_summary = (
            generate_rlm_metadata_package(source_dir, output_dir, family_filter=family)
            if with_metadata
            else None
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(plan.model_dump_json(indent=2))
        return

    console.print(f"\n[bold cyan]RISE Package[/bold cyan] - {plan.bundle_name}")
    console.print(f"Output Dir: [green]{plan.output_dir}[/green]")
    if plan.gated_approvals:
        console.print(
            f"[yellow]Gated Approvals ({len(plan.gated_approvals)}):[/yellow] "
            + ", ".join(plan.gated_approvals)
        )
    else:
        console.print("[green]All human-guided approvals cleared.[/green]")

    csv_table = Table(title="Generated SFDMU PCM Artifacts")
    csv_table.add_column("File", style="cyan")
    csv_table.add_column("Records", justify="right")
    for fname, count in plan.csv_files.items():
        csv_table.add_row(fname, str(count))
    console.print(csv_table)

    if meta_summary:
        console.print(
            f"[green]Metadata emitted:[/green] "
            f"{len(meta_summary.expression_sets)} ExpressionSet(s), "
            f"{len(meta_summary.decision_matrices)} DecisionMatrix(es), "
            f"{len(meta_summary.context_definitions)} ContextDef(s), "
            f"{len(meta_summary.openapi_specs)} OpenAPI spec(s)"
        )


@app.command()
def deploy(
    bundle_dir: Annotated[
        Path,
        typer.Argument(help="Directory containing generated SFDMU export.json and CSVs."),
    ] = DEFAULT_BUNDLE_DIR,
    org: Annotated[
        str | None,
        typer.Option("--org", help="Target Salesforce Revenue Cloud org alias."),
    ] = None,
    execute: Annotated[
        bool,
        typer.Option("--execute", help="Execute live `sf sfdmu run` (default is dry-run)."),
    ] = False,
    db_path: Annotated[
        Path | None,
        typer.Option("--db", help="Optional Migration Registry DB to mark products migrated."),
    ] = DEFAULT_REGISTRY_PATH,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print DeployExecutionResult JSON to stdout."),
    ] = False,
) -> None:
    """Validate a migration bundle (`--dry-run`) or execute SFDMU against a sandbox."""
    try:
        result = execute_sfdmu_bundle(
            bundle_dir=bundle_dir,
            target_org=org,
            dry_run=not execute,
            db_path=db_path,
        )
    except SFDMUError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(result.model_dump_json(indent=2))
        return

    console.print(
        f"[bold cyan]RISE Deploy[/bold cyan] - status: [green]{result.status}[/green] "
        f"({len(result.validated_files)} files validated)"
    )
    if result.notes:
        console.print(result.notes)


@app.command()
def orchestrate(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    pattern: Annotated[
        MigrationPattern,
        typer.Option("--pattern", "-p", help="§10.1 Migration pattern or Hybrid Bridge."),
    ] = MigrationPattern.HYBRID_BRIDGE,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write CoexistenceAssessment JSON here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print CoexistenceAssessment JSON to stdout."),
    ] = False,
) -> None:
    """Generate DRO order decomposition, AssetStatePeriod MACD, and coexistence checks."""
    try:
        assessment = assess_fulfillment_and_coexistence(
            source_dir,
            family_filter=family,
            pattern=pattern,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = assessment.model_dump_json(indent=2)
    _write_output(output, json_payload)

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Orchestrate[/bold cyan] - {assessment.estate_name}")
    console.print(f"Rollout Pattern: [bold]{assessment.rollout_pattern}[/bold]\n")

    plan_table = Table(title="DRO Multi-Site Decomposition Plans")
    plan_table.add_column("Scenario", style="cyan")
    plan_table.add_column("Sites", justify="right")
    plan_table.add_column("Split Strategy")
    plan_table.add_column("Steps", justify="right")
    for plan in assessment.decomposition_plans:
        plan_table.add_row(
            f"{plan.scenario_id}: {plan.scenario_name}",
            str(plan.site_count),
            plan.split_order_strategy,
            str(len(plan.steps)),
        )
    console.print(plan_table)

    coex_table = Table(title="Hybrid Bridge Coexistence Checks")
    coex_table.add_column("ID", style="cyan")
    coex_table.add_column("Domain")
    coex_table.add_column("Status")
    coex_table.add_column("Finding")
    for chk in assessment.coexistence_checks:
        color = "green" if chk.status == CheckStatus.PASS else "yellow"
        coex_table.add_row(
            chk.check_id,
            chk.domain,
            f"[{color}]{chk.status.value}[/{color}]",
            chk.rule,
        )
    console.print(coex_table)

    if output:
        console.print(f"\nSaved DRO & Coexistence JSON -> [green]{output}[/green]")


@app.command()
def reconcile(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    contracts: Annotated[
        Path | None,
        typer.Option("--contracts", "-c", help="Optional contracts_and_assets.json path."),
    ] = None,
    tolerance: Annotated[
        str,
        typer.Option("--tolerance", "-t", help="Allowed MRC variance before hold."),
    ] = "0.01",
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write ReconciliationReport JSON here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print ReconciliationReport JSON to stdout."),
    ] = False,
) -> None:
    """Reconcile CPQ contracts/assets against billing schedules and classify waves."""
    try:
        tol_dec = Decimal(tolerance)
    except InvalidOperation as exc:
        typer.secho(f"Error: Invalid tolerance '{tolerance}'", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    try:
        report = reconcile_contracts_and_billing(
            source_dir,
            contracts_path=contracts,
            tolerance=tol_dec,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = report.model_dump_json(indent=2)
    _write_output(output, json_payload)

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Reconcile[/bold cyan] - {report.estate_name}")
    console.print(
        f"Active Migrate: [bold]{report.active_migrate_count}[/bold] | "
        f"Renewal Cohort: [bold]{report.renewal_cohort_count}[/bold] | "
        f"Archive Only: [bold]{report.archive_only_count}[/bold] | "
        f"Variances: [bold yellow]{report.variance_count}[/bold yellow] | "
        f"Total MRC Variance: [bold]{report.total_variance_mrc}[/bold]\n"
    )

    rec_table = Table(title="Contract, Asset & Billing Reconciliation")
    rec_table.add_column("Contract", style="cyan")
    rec_table.add_column("Account")
    rec_table.add_column("Disposition")
    rec_table.add_column("CPQ MRC", justify="right")
    rec_table.add_column("Billing MRC", justify="right")
    rec_table.add_column("Variance", justify="right")
    rec_table.add_column("Status")
    for item in report.items:
        color = (
            "green"
            if item.status == ReconciliationStatus.RECONCILED
            else ("yellow" if item.status == ReconciliationStatus.VARIANCE_DETECTED else "dim")
        )
        rec_table.add_row(
            item.contract_id,
            item.account_name,
            item.disposition.value,
            str(item.cpq_mrc),
            str(item.billing_mrc),
            str(item.variance_mrc),
            f"[{color}]{item.status.value}[/{color}]",
        )
    console.print(rec_table)

    if output:
        console.print(f"\nSaved reconciliation JSON -> [green]{output}[/green]")


@app.command()
def innovate(
    pack_id: Annotated[
        str | None,
        typer.Argument(help="Optional pack ID (`private-5g`, `sdwan`, `iot`) to inspect."),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Export selected pack or catalog JSON here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print InnovationPack JSON to stdout."),
    ] = False,
) -> None:
    """List or export P2 Revenue Innovation Packs (Private 5G, SD-WAN, IoT)."""
    try:
        if pack_id:
            selected = get_innovation_pack(pack_id)
            json_payload = selected.model_dump_json(indent=2)
            _write_output(output, json_payload)
            if as_json:
                typer.echo(json_payload)
                return
            console.print(f"\n[bold cyan]RISE Innovate[/bold cyan] - {selected.name}")
            console.print(f"SKU: [bold]{selected.sample_offer.sku}[/bold] | {selected.summary}")
            console.print(f"TM Forum APIs: {', '.join(selected.tm_forum_apis)}")
            return

        packs = list_innovation_packs()
    except KeyError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = "[" + ", ".join(p.model_dump_json(indent=2) for p in packs) + "]"
    _write_output(output, json_payload)
    if as_json:
        typer.echo(json_payload)
        return

    table = Table(title="P2 Revenue Innovation Packs (RISE Innovate)")
    table.add_column("Pack ID", style="cyan")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Offer SKU")
    table.add_column("TM Forum APIs")
    for p in packs:
        table.add_row(
            p.pack_id,
            p.name,
            p.category,
            p.sample_offer.sku,
            ", ".join(p.tm_forum_apis),
        )
    console.print(table)


@app.command()
def twin(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    db_path: Annotated[
        Path | None,
        typer.Option("--db", help="Optional Migration Registry DB path."),
    ] = DEFAULT_REGISTRY_PATH,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write DigitalMigrationTwin JSON here."),
    ] = None,
    report: Annotated[
        Path | None,
        typer.Option("--report", "-r", help="Write Markdown twin evidence dossier here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print DigitalMigrationTwin JSON to stdout."),
    ] = False,
) -> None:
    """Assemble the living Digital Migration Twin across all studios."""
    try:
        model = build_digital_migration_twin(
            source_dir,
            family_filter=family,
            db_path=db_path,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = model.model_dump_json(indent=2)
    _write_output(output, json_payload)
    if report:
        _write_output(report, render_twin_markdown(model))

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]Digital Migration Twin[/bold cyan] - {model.estate_name}")
    console.print(
        f"Readiness: [bold green]{model.readiness_score_pct}%[/bold green] | "
        f"Equivalence: [bold]{model.equivalence_matched_count}/"
        f"{model.equivalence_scenarios_total}[/bold] | "
        f"Reconciled Contracts: [bold]{model.reconciled_contracts_count}[/bold] "
        f"(Variances: [yellow]{model.variance_contracts_count}[/yellow])"
    )
    if model.signoff_blockers:
        console.print("\n[yellow]Sign-Off Blockers:[/yellow]")
        for b in model.signoff_blockers:
            console.print(f"  - {b}")
    else:
        console.print("\n[green]No sign-off blockers remaining.[/green]")


@app.command("agents")
def run_agents(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    db_path: Annotated[
        Path | None,
        typer.Option("--db", help="Optional Migration Registry DB path."),
    ] = DEFAULT_REGISTRY_PATH,
    provider: Annotated[
        str,
        typer.Option(
            "--provider",
            help="LLM provider (`offline`, `openai`, `anthropic`, `gemini`).",
        ),
    ] = "offline",
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print AgentWorkforceReport JSON to stdout."),
    ] = False,
) -> None:
    """Run the LangGraph Control Tower Agent Workforce over a CPQ snapshot."""
    try:
        report = run_agent_workforce(
            source_dir,
            family_filter=family,
            db_path=db_path,
            provider=provider,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(report.model_dump_json(indent=2))
        return

    console.print(f"\n[bold cyan]LangGraph Agent Workforce[/bold cyan] - {report.estate_name}")
    console.print(f"Pipeline: [bold]{' -> '.join(report.executed_agents)}[/bold]")
    console.print(
        f"Gate Status: [yellow]{report.gate_status}[/yellow] | "
        f"Equivalence: {report.equivalence_matched}/{report.equivalence_total} | "
        f"Proposals: {len(report.proposals)}"
    )
    console.print(f"Next Action: {report.next_action}")


@app.command()
def workshop(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to the CPQ metadata snapshot directory."),
    ] = Path("synthetic-data/euroconnect"),
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    db_path: Annotated[
        Path | None,
        typer.Option("--db", help="Optional Migration Registry DB path."),
    ] = DEFAULT_REGISTRY_PATH,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write CustomerWorkshopPack JSON here."),
    ] = None,
    report: Annotated[
        Path | None,
        typer.Option("--report", "-r", help="Write Markdown workshop dossier here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print CustomerWorkshopPack JSON to stdout."),
    ] = False,
) -> None:
    """Generate the §12–§14 Customer Assessment Workshop & EuroConnect Demo Pack."""
    try:
        pack = generate_customer_workshop_pack(
            source_dir,
            family_filter=family,
            db_path=db_path,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = pack.model_dump_json(indent=2)
    _write_output(output, json_payload)
    if report:
        _write_output(report, render_workshop_markdown(pack))
    if as_json:
        typer.echo(json_payload)
        return

    console.print(
        f"\n[bold cyan]TELCO RISE Customer Workshop Pack[/bold cyan] - {pack.estate_name}"
    )
    console.print(pack.executive_proposition)
    console.print(
        f"Demo Moments: {len(pack.demo_moments)} | "
        f"MVP Criteria Verified: {len(pack.mvp_scorecard)} | "
        f"Practice Offerings: {len(pack.practice_offerings)}"
    )


@app.command("ingest-rates")
def ingest_rates(
    csv_path: Annotated[
        Path,
        typer.Argument(help="Path to custom CPQ / spreadsheet CSV rate card."),
    ] = Path("synthetic-data/fiberco-rates/rate_card.csv"),
    sku: Annotated[
        str,
        typer.Option("--sku", help="Commercial Offer SKU code to generate."),
    ] = "FIBER-CUSTOM-DIA",
    name: Annotated[
        str,
        typer.Option("--name", help="Commercial Offer name."),
    ] = "Regional Fiber Custom Rate Card Offer",
    family: Annotated[
        str,
        typer.Option("--family", "-f", help="Target product family name."),
    ] = "Fiber & Wholesale",
    output_dir: Annotated[
        Path,
        typer.Option(
            "--output-dir",
            "-o",
            help="Directory to write canonical EstateSnapshot JSON.",
        ),
    ] = Path(".agent-runtime/custom-rate-snapshot"),
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print RateCardIngestResult JSON to stdout."),
    ] = False,
) -> None:
    """Ingest a CSV rate card into an EstateSnapshot + DecisionMatrix RLM plan."""
    try:
        res = ingest_rate_card_csv(
            csv_path=csv_path,
            output_dir=output_dir,
            sku=sku,
            offer_name=name,
            family=family,
        )
    except (FileNotFoundError, ValueError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    console.print(
        f"[bold cyan]RISE Ingest Rates[/bold cyan] - {res.offer_sku} "
        f"({res.row_count} rows, fields: {', '.join(res.matched_fields)}) -> {res.output_dir}"
    )


@app.command("consolidate")
def consolidate_orgs(
    source_dirs: Annotated[
        list[Path],
        typer.Argument(help="Two or more estate snapshot directories to consolidate."),
    ],
    family: Annotated[
        str | None,
        typer.Option("--family", "-f", help="Optional product family filter."),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write FederatedConsolidationPlan JSON here."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print FederatedConsolidationPlan JSON to stdout."),
    ] = False,
) -> None:
    """Deduplicate multi-org / M&A estates into Global TMF620 + Local Rate Overlays."""
    try:
        plan = consolidate_multi_org_estates(source_dirs, family_filter=family)
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = plan.model_dump_json(indent=2)
    _write_output(output, json_payload)
    if as_json:
        typer.echo(json_payload)
        return

    console.print(
        f"[bold cyan]RISE Federated Consolidation[/bold cyan] - "
        f"Orgs: {', '.join(plan.source_orgs)} | "
        f"Global SKUs: {plan.global_master_count} | "
        f"Duplicate Clusters: {plan.duplicate_clusters_count}"
    )


@app.command("modernize-sfi")
def modernize_sfi_core(
    source_dir: Annotated[
        Path,
        typer.Argument(help="Path to an SFI / Vlocity CME snapshot directory."),
    ] = Path("synthetic-data/sfi-enterprise"),
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print SfiCoreRuntimeReport JSON to stdout."),
    ] = False,
) -> None:
    """Assess SFI Managed Package -> Core Communications Cloud & Standard OmniStudio Runtime."""
    try:
        snap = load_estate_snapshot(source_dir)
        report = assess_sfi_managed_to_core_runtime(snap)
    except (FileNotFoundError, NotADirectoryError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(report.model_dump_json(indent=2))
        return

    console.print(
        f"[bold cyan]RISE SFI Core Runtime[/bold cyan] - {report.estate_name} | "
        f"Active Migrate: {report.active_components_to_migrate} | "
        f"Retire: {report.retire_candidates_count}"
    )


@app.command()
def doctor(
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Print environment health JSON to stdout."),
    ] = False,
) -> None:
    """Check Python toolchain, Salesforce CLI, pinned upstream SHA, and configured backends."""
    pin_path = Path("upstream/foundations-pin.json")
    pin_sha = None
    if pin_path.exists():
        pin_sha = json.loads(pin_path.read_text(encoding="utf-8")).get("pinned_commit_sha")

    diag = {
        "python_version": ".".join(str(v) for v in sys.version_info[:3]),
        "uv_available": shutil.which("uv") is not None,
        "sf_cli_available": shutil.which("sf") is not None,
        "upstream_foundations_pinned_sha": pin_sha,
        "postgres_configured": bool(os.environ.get("RISE_DATABASE_URL")),
        "credential_key_configured": bool(os.environ.get("RISE_CREDENTIAL_KEY")),
        "llm_provider_configured": any(
            bool(os.environ.get(k))
            for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY")
        ),
    }
    if as_json:
        typer.echo(json.dumps(diag, indent=2))
        return

    console.print("[bold cyan]TELCO RISE Doctor[/bold cyan]")
    for key, val in diag.items():
        console.print(f"  - {key}: [bold]{val}[/bold]")


def main() -> None:
    """Entrypoint for the `rise` console script."""
    app()


if __name__ == "__main__":
    main()
