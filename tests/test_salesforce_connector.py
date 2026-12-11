"""Tests for PII redaction and read-only Salesforce CLI (`sf`) connector."""

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.connectors import SalesforceCLIConnector, SalesforceCLIError
from telco_rise.discovery import discover_snapshot, redact_text

runner = CliRunner()


def test_redact_text_scrubs_pii_and_tokens() -> None:
    raw = (
        "Contact billing@euroconnect.example or +49 30 12345678; "
        "Auth Bearer abcdef1234567890 token 00D5g000008AbCd!AQEAQSecretSessionToken12345"
    )
    scrubbed = redact_text(raw)

    assert "billing@euroconnect.example" not in scrubbed
    assert "12345678" not in scrubbed
    assert "abcdef1234567890" not in scrubbed
    assert "AQEAQSecretSessionToken12345" not in scrubbed
    assert "[REDACTED_EMAIL]" in scrubbed
    assert "[REDACTED_PHONE]" in scrubbed
    assert "[REDACTED_AUTH_HEADER]" in scrubbed
    assert "[REDACTED_SF_TOKEN]" in scrubbed


def test_salesforce_cli_connector_extracts_and_discovers_non_ec_skus() -> None:
    def fake_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        query = args[args.index("--query") + 1]
        if "FROM Product2" in query:
            records = [
                {
                    "Id": "01t001",
                    "ProductCode": "FIBER-10G",
                    "Name": "Fiber 10G <script>alert(1)</script>",
                    "Family": "Wholesale",
                    "IsActive": True,
                    "SBQQ__ChargeType__c": "Recurring",
                },
                {
                    "Id": "01t002",
                    "ProductCode": "CPE-XG",
                    "Name": "Edge CPE admin@acme.com",
                    "Family": "Wholesale",
                    "IsActive": True,
                    "SBQQ__ChargeType__c": "One-Time",
                },
            ]
        elif "FROM SBQQ__ProductOption__c" in query:
            records = [
                {
                    "Id": "a0O001",
                    "Name": "OPT-CPE",
                    "SBQQ__ConfiguredSKU__c": "01t001",
                    "SBQQ__OptionalSKU__c": "01t002",
                    "SBQQ__Required__c": True,
                    "SBQQ__Quantity__c": 1,
                }
            ]
        elif "FROM SBQQ__CustomScript__c" in query:
            records = [
                {
                    "Id": "a0Q001",
                    "Name": "WholesaleQCP",
                    "SBQQ__QuoteFields__c": "Term__c",
                    "SBQQ__QuoteLineFields__c": "SBQQ__ProductCode__c",
                    "SBQQ__Code__c": "if (code === 'FIBER-10G') { price += 10; }",
                }
            ]
        else:
            records = []
        return subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout=json.dumps({"result": {"records": records}}),
            stderr="",
        )

    connector = SalesforceCLIConnector(runner=fake_runner)
    snapshot = connector.extract_snapshot("my-cpq-sbx")

    assert snapshot.estate_name == "Salesforce Org (my-cpq-sbx)"
    assert "[REDACTED_EMAIL]" in snapshot.products[1]["Name"]
    assert "admin@acme.com" not in snapshot.products[1]["Name"]

    graph = discover_snapshot(snapshot)
    qcp_edges = [e for e in graph.edges if e.source_id == "qcp:a0Q001"]
    assert len(qcp_edges) == 1
    assert qcp_edges[0].target_id == "product:FIBER-10G"


def test_salesforce_cli_connector_raises_on_required_failure() -> None:
    def failing_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=args, returncode=1, stdout="", stderr="No org auth")

    connector = SalesforceCLIConnector(runner=failing_runner)
    with pytest.raises(SalesforceCLIError, match="No org auth"):
        connector.extract_snapshot("bad-alias")


def test_rise_discover_org_cli_exports_redacted_snapshot(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_extract(self: SalesforceCLIConnector, org_alias: str) -> object:
        from telco_rise.discovery.loader import EstateSnapshot

        return EstateSnapshot(
            estate_name=f"Salesforce Org ({org_alias})",
            products=[
                {
                    "Id": "01t1",
                    "ProductCode": "VPN-CORE",
                    "Name": "VPN Core",
                    "IsActive": True,
                }
            ],
            features=[],
            options=[],
            product_rules=[],
            price_rules=[],
            lookup_queries=[],
            discount_schedules=[],
            qcp_scripts=[],
            apex_classes=[],
            flows=[],
            integrations=[],
        )

    monkeypatch.setattr(SalesforceCLIConnector, "extract_snapshot", fake_extract)
    snap_dir = tmp_path / "exported"
    html_file = tmp_path / "graph.html"

    result = runner.invoke(
        app,
        [
            "discover",
            "--org",
            "demo-sbx",
            "--export-snapshot",
            str(snap_dir),
            "--html",
            str(html_file),
        ],
    )
    assert result.exit_code == 0
    assert (snap_dir / "products.json").exists()
    assert html_file.exists()
    assert "VPN Core" in html_file.read_text(encoding="utf-8")
