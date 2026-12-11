"""Tests for standalone interactive HTML dependency graph generation."""

from pathlib import Path

from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.discovery import discover_estate, render_html_graph

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_render_html_graph_is_standalone_and_escapes_script_tags() -> None:
    graph = discover_estate(EUROCONNECT_DIR)
    graph.nodes[-1].name = "Malicious </script><script>alert(1)</script>"

    html_doc = render_html_graph(graph)

    assert "<!DOCTYPE html>" in html_doc
    assert "<script src=" not in html_doc
    assert "<link rel=" not in html_doc
    assert "</script><script>alert(1)" not in html_doc
    assert "\\u003c/script\\u003e" in html_doc
    assert "EuroConnectQCP" in html_doc


def test_rise_discover_cli_writes_html_graph(tmp_path: Path) -> None:
    html_file = tmp_path / "euroconnect.html"
    result = runner.invoke(
        app,
        ["discover", str(EUROCONNECT_DIR), "--html", str(html_file)],
    )
    assert result.exit_code == 0
    assert html_file.exists()
    content = html_file.read_text(encoding="utf-8")
    assert "Component Inspector" in content
    assert "EC-DIA-BASE" in content
