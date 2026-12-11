"""Full TMF620-TMF679 BSS Bridge contract, RAML/OpenAPI & Split-Horizon generator (Spec 022)."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

_TMF_CONTRACTS: list[tuple[str, str, str, str, str]] = [
    (
        "TMF620",
        "/tmf-api/productCatalogManagement/v4/productOffering",
        "get",
        "listProductOfferings",
        "Commercial Product Catalog sync from Revenue Cloud PCM",
    ),
    (
        "TMF679",
        "/tmf-api/productOfferingQualificationManagement/v4/checkProductOfferingQualification",
        "post",
        "checkProductOfferingQualification",
        "Commercial offering qualification against PCM rules",
    ),
    (
        "TMF648",
        "/tmf-api/quoteManagement/v4/quote",
        "post",
        "createEnterpriseQuote",
        "Multi-site commercial quote capture into Revenue Cloud",
    ),
    (
        "TMF651",
        "/tmf-api/agreementManagement/v4/agreement",
        "post",
        "syncCommercialAgreement",
        "Frame agreement & contractual pricing synchronization",
    ),
    (
        "TMF622",
        "/tmf-api/productOrderingManagement/v4/productOrder",
        "post",
        "submitProductOrder",
        "Commercial order submission into Revenue Cloud DRO",
    ),
    (
        "TMF637",
        "/tmf-api/productInventory/v4/product",
        "get",
        "listCommercialAssets",
        "Unified Asset & AssetStatePeriod commercial inventory sync",
    ),
    (
        "TMF645",
        "/tmf-api/serviceQualificationManagement/v4/checkServiceQualification",
        "post",
        "checkServiceQualification",
        "Pre-quote On-Net / Near-Net / Off-Net serviceability against Operator OSS",
    ),
    (
        "TMF641",
        "/tmf-api/serviceOrdering/v4/serviceOrder",
        "post",
        "submitServiceOrder",
        "DRO -> Operator OSS / CAMARA slice provisioning handoff",
    ),
    (
        "TMF638",
        "/tmf-api/serviceInventory/v4/service",
        "get",
        "queryServiceInventory",
        "Active Customer-Facing Service (CFS) inventory lookup",
    ),
    (
        "TMF639",
        "/tmf-api/resourceInventoryManagement/v4/resource",
        "get",
        "queryResourceInventory",
        "Network & optical Resource-Facing Service (RFS) reservation lookup",
    ),
    (
        "TMF635",
        "/tmf-api/usageManagement/v4/usage",
        "post",
        "ingestUsageRecords",
        "High-volume mediation / NaaS CAMARA usage summary sync",
    ),
    (
        "TMF678",
        "/tmf-api/customerBillManagement/v4/customerBill",
        "post",
        "syncBillingSchedule",
        "Commercial billing schedule & invoice reconciliation with External BSS/SAP",
    ),
]


class BssBridgeBundle(BaseModel):
    """Paths to generated TM Forum OpenAPI 3.1, RAML 1.0, MuleSoft, and guard files."""

    openapi_path: str
    raml_path: str
    mulesoft_artifacts: list[str]
    split_horizon_guard_path: str
    covered_tmf_apis: list[str]


def generate_bss_bridge_contracts(
    estate_name: str,
    integrations_dir: Path,
) -> BssBridgeBundle:
    """Emit full TMF620-TMF679 OpenAPI 3.1, RAML 1.0, MuleSoft, and split-horizon contracts."""
    integrations_dir.mkdir(parents=True, exist_ok=True)
    mulesoft_dir = integrations_dir / "mulesoft"
    mulesoft_dir.mkdir(parents=True, exist_ok=True)

    paths_spec: dict[str, Any] = {}
    raml_lines = [
        "#%RAML 1.0",
        f"title: TELCO RISE TM Forum Integration Bridge - {estate_name}",
        "version: v1",
        "mediaType: application/json",
    ]
    contract_tests: list[dict[str, Any]] = []

    for tmf_id, uri, method, op_id, desc in _TMF_CONTRACTS:
        paths_spec[uri] = {
            method: {
                "summary": f"{tmf_id}: {desc}",
                "operationId": op_id,
                "responses": {
                    "202" if tmf_id in ("TMF635", "TMF678") else "200": {
                        "description": desc,
                    }
                },
            }
        }
        raml_lines.extend(
            [
                f"{uri}:",
                f"  {method}:",
                f"    description: {tmf_id} - {desc}",
                "    responses:",
                f"      {'202' if tmf_id in ('TMF635', 'TMF678') else '200'}:",
                f"        description: {desc}",
            ]
        )
        contract_tests.append(
            {
                "id": f"CT-{tmf_id}",
                "tmf_api": tmf_id,
                "endpoint": uri,
                "method": method.upper(),
                "expected_status": 202 if tmf_id in ("TMF635", "TMF678") else 200,
                "retry_policy": {"max_retries": 3, "backoff": "exponential"},
            }
        )

    openapi_path = integrations_dir / "tmf-bridge-openapi.json"
    openapi_path.write_text(
        json.dumps(
            {
                "openapi": "3.1.0",
                "info": {
                    "title": f"TELCO RISE TM Forum Integration Bridge - {estate_name}",
                    "version": "1.0.0",
                },
                "paths": paths_spec,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    raml_path = integrations_dir / "tmf-bridge.raml"
    raml_path.write_text("\n".join(raml_lines) + "\n", encoding="utf-8")

    mule_flow_path = mulesoft_dir / "tmf645-feasibility-flow.xml"
    mule_flow_path.write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<mule xmlns="http://www.mulesoft.org/schema/mule/core">',
                '  <flow name="rise-tmf645-feasibility-flow">',
                '    <until-successful maxRetries="3" millisBetweenRetries="2000">',
                (
                    '      <logger level="INFO" '
                    'message="Dispatching TMF645 qualification to Operator OSS"/>'
                ),
                "    </until-successful>",
                "    <error-handler>",
                '      <on-error-propagate enableNotifications="true" logException="true">',
                '        <logger level="ERROR" message="Route failed TMF645 request to DLQ"/>',
                "      </on-error-propagate>",
                "    </error-handler>",
                "  </flow>",
                "</mule>",
                "",
            ]
        ),
        encoding="utf-8",
    )

    dwl_path = mulesoft_dir / "transform-offer.dwl"
    dwl_path.write_text(
        "\n".join(
            [
                "%dw 2.0",
                "output application/json",
                "---",
                "{",
                f'  estate: "{estate_name}",',
                "  tmfApi: 'TMF645',",
                "  quoteId: payload.quoteId,",
                "  siteCount: payload.siteCount default 1,",
                "  distanceKm: payload.distanceKm default 0",
                "}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    contract_tests_path = mulesoft_dir / "contract-tests.json"
    contract_tests_path.write_text(
        json.dumps(
            {
                "suite": "TM Forum Commercial-to-BSS Bridge Contract Tests",
                "total_apis": len(contract_tests),
                "tests": contract_tests,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    guard_path = mulesoft_dir / "split-horizon-guard.json"
    guard_path.write_text(
        json.dumps(
            {
                "rule": "Single Active Master per Commercial Entity Cohort",
                "ownership": {
                    "new_offers_and_quotes": "Salesforce Revenue Cloud (TMF620 / TMF648)",
                    "legacy_in_flight_contracts": "Legacy BSS / CPQ (read-only mirror in RC)",
                    "network_cfs_rfs_fulfillment": (
                        "Operator OSS via DRO (TMF641 / TMF638 / TMF639)"
                    ),
                    "mediation_rating_and_invoicing": (
                        "External OCS / ERP Billing (TMF635 / TMF678)"
                    ),
                },
                "dual_write_blocked": True,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return BssBridgeBundle(
        openapi_path=str(openapi_path),
        raml_path=str(raml_path),
        mulesoft_artifacts=[str(mule_flow_path), str(dwl_path), str(contract_tests_path)],
        split_horizon_guard_path=str(guard_path),
        covered_tmf_apis=[item[0] for item in _TMF_CONTRACTS],
    )
