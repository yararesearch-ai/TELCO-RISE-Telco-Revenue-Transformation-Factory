"""Tests for deployable Revenue Cloud Metadata XML and OpenAPI contract generator."""

import json
from pathlib import Path

from lxml import etree
from typer.testing import CliRunner

from telco_rise.cli.app import app
from telco_rise.metadata_gen import generate_rlm_metadata_package

EUROCONNECT_DIR = Path("synthetic-data/euroconnect")
runner = CliRunner()


def test_generate_rlm_metadata_package_produces_valid_xml_and_openapi(tmp_path: Path) -> None:
    summary = generate_rlm_metadata_package(
        EUROCONNECT_DIR,
        tmp_path,
        family_filter="Enterprise Connectivity",
    )

    assert Path(summary.sfdx_project_path).exists()
    assert len(summary.expression_sets) == 1
    assert len(summary.decision_matrices) == 2
    assert len(summary.context_definitions) == 1
    assert len(summary.openapi_specs) == 1
    assert len(summary.raml_specs) == 1
    assert len(summary.mulesoft_artifacts) == 3
    assert summary.reporting_plan_path and Path(summary.reporting_plan_path).exists()
    assert "#%RAML 1.0" in Path(summary.raml_specs[0]).read_text(encoding="utf-8")

    es_root = etree.parse(summary.expression_sets[0]).getroot()
    assert es_root.tag.endswith("ExpressionSetDefinition")

    dm_root = etree.parse(summary.decision_matrices[0]).getroot()
    assert dm_root.tag.endswith("DecisionMatrixDefinition")

    openapi = json.loads(Path(summary.openapi_specs[0]).read_text(encoding="utf-8"))
    assert openapi["openapi"] == "3.1.0"
    tmf_path = "/tmf-api/serviceQualificationManagement/v4/checkServiceQualification"
    assert tmf_path in openapi["paths"]


def test_rise_package_with_metadata_cli(tmp_path: Path) -> None:
    res = runner.invoke(
        app,
        [
            "package",
            str(EUROCONNECT_DIR),
            "--family",
            "Enterprise Connectivity",
            "--output-dir",
            str(tmp_path),
            "--with-metadata",
        ],
    )
    assert res.exit_code == 0
    assert "Metadata emitted:" in res.stdout
    assert (tmp_path / "sfdx-project.json").exists()
