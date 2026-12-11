"""Repo-owned `rise` CLI wrapping TELCO RISE core services."""

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from telco_rise import __version__
from telco_rise.connectors import (
    SalesforceCLIConnector,
    SalesforceCLIError,
    write_snapshot_dir,
)
from telco_rise.discovery import (
    discover_estate,
    discover_snapshot,
    render_html_graph,
    render_markdown_report,
)
from telco_rise.equivalence import run_assurance_suite
from telco_rise.mapping import build_mapping_plan
from telco_rise.registry import DEFAULT_REGISTRY_PATH, MigrationRegistry
from telco_rise.schemas.equivalence import EquivalenceStatus
from telco_rise.schemas.registry import MigrationState

app = typer.Typer(
    name="rise",
    help="TELCO RISE — AI-led Salesforce CPQ to Revenue Cloud transformation factory.",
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

    console.print(f"\n[bold cyan]RISE Discover[/bold cyan] — {graph.estate_name}")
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

    console.print(f"\n[bold cyan]RISE Map[/bold cyan] — {plan.estate_name}")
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

    approved: set[str] = {"a0QEC0000001001"} if apply_proposals else set()
    if db_path and db_path.exists():
        approved.update(MigrationRegistry(db_path).approved_proposal_ids())
    try:
        result = run_assurance_suite(
            source_dir=source_dir,
            scenarios_path=scenarios,
            tolerance_amount=tol_decimal,
            approved_proposal_ids=approved,
        )
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    json_payload = result.model_dump_json(indent=2)
    _write_output(output, json_payload)

    if as_json:
        typer.echo(json_payload)
        return

    console.print(f"\n[bold cyan]RISE Assure[/bold cyan] — {result.estate_name}")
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


def main() -> None:
    """Entrypoint for the `rise` console script."""
    app()


if __name__ == "__main__":
    main()
