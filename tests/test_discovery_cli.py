"""Tests for CPQ discovery graph builder and `rise discover` CLI."""

import json
from pathlib import Path

from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.discovery import discover_estate
from telco_rise.schemas import Disposition, NodeKind

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_discover_euroconnect_full_estate() -> None:
    graph = discover_estate(EUROCONNECT_DIR)

    assert graph.summary.total_nodes >= 20
    assert graph.summary.total_edges >= 15
    assert graph.summary.cluster_count >= 2

    by_id = {n.id: n for n in graph.nodes}
    assert by_id["product:EC-LEGACY-ISDN"].disposition == Disposition.RETIRE_OR_CONSOLIDATE
    assert by_id["qcp:a0QEC0000001001"].disposition == Disposition.REDESIGN_FOR_RC
    assert by_id["integration:INT-EC-001"].disposition == Disposition.COEXIST_TEMPORARILY

    qcp_edges = [
        e for e in graph.edges if e.source_id == "qcp:a0QEC0000001001"
    ]
    qcp_targets = {e.target_id for e in qcp_edges}
    assert qcp_targets == {"product:EC-DIA-BASE", "product:EC-NRC-INSTALL"}


def test_discover_family_filter_excludes_unrelated_families() -> None:
    graph = discover_estate(EUROCONNECT_DIR, family_filter="Enterprise Connectivity")
    product_skus = {
        n.attributes["sku"]
        for n in graph.nodes
        if n.kind == NodeKind.PRODUCT
    }
    assert "EC-DIA-BASE" in product_skus
    assert "EC-SDWAN-BASE" not in product_skus


def test_rise_discover_cli_outputs_files(tmp_path: Path) -> None:
    out_json = tmp_path / "estate.json"
    out_md = tmp_path / "report.md"

    result = runner.invoke(
        app,
        [
            "discover",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output",
            str(out_json),
            "--report",
            str(out_md),
        ],
    )

    assert result.exit_code == 0
    assert "RISE Discover" in result.stdout
    assert out_json.exists()
    assert out_md.exists()

    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["family_filter"] == "Enterprise Connectivity"
    assert parsed["summary"]["total_nodes"] > 0
    assert "# RISE Discover Assessment" in out_md.read_text(encoding="utf-8")


def test_rise_discover_cli_missing_dir_fails_cleanly(tmp_path: Path) -> None:
    result = runner.invoke(app, ["discover", str(tmp_path / "nonexistent")])
    assert result.exit_code == 1
    assert "Error:" in result.stderr
