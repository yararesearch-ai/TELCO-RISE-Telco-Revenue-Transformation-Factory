"""Read-only CPQ estate discovery and dependency graph analysis."""

from telco_rise.discovery.html_report import render_html_graph
from telco_rise.discovery.loader import EstateSnapshot, load_estate_snapshot
from telco_rise.discovery.redactor import redact_records, redact_text
from telco_rise.discovery.scanner import (
    discover_estate,
    discover_snapshot,
    render_markdown_report,
)

__all__ = [
    "EstateSnapshot",
    "discover_estate",
    "discover_snapshot",
    "load_estate_snapshot",
    "redact_records",
    "redact_text",
    "render_html_graph",
    "render_markdown_report",
]
