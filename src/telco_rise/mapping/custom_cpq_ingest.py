"""Deterministic CSV rate-card ingestion for custom/spreadsheet CPQ estates (§10 / Path 4)."""

import csv
import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from telco_rise.mapping.cpq_to_ir import RevenueCloudMappingPlan, build_mapping_plan


class RateCardIngestResult(BaseModel):
    """Summary of ingested custom rate card snapshot and generated RLM mapping plan."""

    estate_name: str
    offer_sku: str
    install_sku: str
    output_dir: str
    row_count: int
    matched_fields: list[str]
    mapping_plan: RevenueCloudMappingPlan


def _parse_rows(csv_text: str) -> tuple[list[str], list[dict[str, Any]]]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise ValueError("Rate card CSV is empty or missing header columns.")
    headers = [h.strip() for h in reader.fieldnames if h and h.strip()]
    if "MRC" not in headers:
        raise ValueError("Rate card CSV must contain an `MRC` column.")

    rows: list[dict[str, Any]] = []
    for idx, raw in enumerate(reader, start=1):
        cleaned = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
        try:
            mrc = Decimal(cleaned["MRC"]).quantize(Decimal("0.01"))
            nrc = Decimal(cleaned.get("NRC") or "0.00").quantize(Decimal("0.01"))
            markup = Decimal(cleaned.get("Carrier_Tail_Markup") or "0.00").quantize(
                Decimal("0.01")
            )
        except Exception as exc:
            raise ValueError(f"Invalid numeric Decimal currency on row {idx}: {exc}") from exc

        cleaned["MRC"] = str(mrc)
        cleaned["NRC"] = str(nrc)
        cleaned["Carrier_Tail_Markup"] = str(markup)
        cleaned["Effective_MRC"] = str((mrc + markup).quantize(Decimal("0.01")))
        rows.append(cleaned)

    if not rows:
        raise ValueError("Rate card CSV contains headers but zero data rows.")

    excluded = {"MRC", "NRC", "Carrier_Tail_Markup", "Effective_MRC"}
    matched_fields = [h for h in headers if h not in excluded]
    return matched_fields, rows


def ingest_rate_card_csv(
    csv_path: Path | None = None,
    *,
    csv_text: str | None = None,
    output_dir: Path,
    sku: str = "FIBER-CUSTOM-DIA",
    offer_name: str = "Regional Fiber Custom Rate Card Offer",
    family: str = "Fiber & Wholesale",
    currency: str = "EUR",
    estate_name: str | None = None,
) -> RateCardIngestResult:
    """Ingest a CSV pricing sheet into a canonical EstateSnapshot + TelcoOfferIR plan."""
    if csv_text is None:
        if csv_path is None or not csv_path.exists():
            raise FileNotFoundError(f"Rate card CSV not found: {csv_path}")
        csv_text = csv_path.read_text(encoding="utf-8")

    matched_fields, rows = _parse_rows(csv_text)
    first_row = rows[0]
    default_term = int(first_row.get("Term_Months") or 36)
    base_mrc = first_row["MRC"]
    base_nrc = first_row["NRC"]
    install_sku = f"{sku}-INSTALL"
    resolved_estate = estate_name or f"Custom Rate Card ({sku})"

    output_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, Any]] = {
        "products.json": {
            "estate_name": resolved_estate,
            "records": [
                {
                    "Id": f"01tCST{sku[:8]}1",
                    "ProductCode": sku,
                    "Name": offer_name,
                    "Family": family,
                    "IsActive": True,
                    "ListPrice": float(Decimal(base_mrc)),
                    "SBQQ__ChargeType__c": "Recurring",
                    "SBQQ__SubscriptionTerm__c": default_term,
                },
                {
                    "Id": f"01tCST{sku[:8]}2",
                    "ProductCode": install_sku,
                    "Name": f"{offer_name} Installation NRC",
                    "Family": family,
                    "IsActive": True,
                    "ListPrice": float(Decimal(base_nrc)),
                    "SBQQ__ChargeType__c": "One-Time",
                    "SBQQ__SubscriptionTerm__c": None,
                },
            ],
        },
        "features_and_options.json": {
            "features": [
                {
                    "Id": f"a0FCST{sku[:6]}1",
                    "Name": "Site Access & Installation",
                    "SBQQ__ConfiguredSKU__c": sku,
                    "SBQQ__MinOptionCount__c": 1,
                    "SBQQ__MaxOptionCount__c": 1,
                    "SBQQ__Number__c": 1,
                }
            ],
            "options": [
                {
                    "Id": f"a0OCST{sku[:6]}1",
                    "Name": f"{sku} -> {install_sku}",
                    "SBQQ__ConfiguredSKU__c": sku,
                    "SBQQ__OptionalSKU__c": install_sku,
                    "SBQQ__Feature__c": f"a0FCST{sku[:6]}1",
                    "SBQQ__Required__c": True,
                    "SBQQ__Quantity__c": 1,
                }
            ],
        },
        "product_rules.json": {"records": []},
        "price_rules.json": {
            "price_rules": [
                {
                    "Id": f"a0PCST{sku[:6]}1",
                    "Name": f"{sku}_Rate_Card_Matrix_Rule",
                    "SBQQ__Active__c": True,
                    "SBQQ__EvaluationEvent__c": "After Calculate",
                    "SBQQ__EvaluationOrder__c": 10,
                    "target_skus": [sku, install_sku],
                    "lookup_query_ids": [f"a0LCST{sku[:6]}1"],
                    "logic_summary": (
                        f"Looks up rate by {', '.join(matched_fields)} and applies "
                        "MRC, NRC, and Carrier_Tail_Markup."
                    ),
                }
            ],
            "lookup_queries": [
                {
                    "Id": f"a0LCST{sku[:6]}1",
                    "Name": f"{sku}_Rate_Card_Matrix",
                    "target_skus": [sku],
                    "install_sku": install_sku,
                    "matched_fields": matched_fields,
                    "matrix_rows": rows,
                }
            ],
        },
        "discount_schedules.json": {"records": []},
        "qcp_scripts.json": {"records": []},
        "apex_and_flows.json": {"apex_classes": [], "flows": [], "integrations": []},
        "canonical_quotes.json": {
            "scenarios": [
                {
                    "scenario_id": f"CST-SCEN-{idx:03d}",
                    "name": f"{sku} Rate Card Row {idx}",
                    "customer_segment": "Enterprise",
                    "currency": currency,
                    "term_months": int(row.get("Term_Months") or default_term),
                    "site_count": 1,
                    "lines": [
                        {
                            "sku": sku,
                            "quantity": "1",
                            "requested_discount_pct": "0",
                            "selected_attributes": {f: row[f] for f in matched_fields},
                        },
                        {
                            "sku": install_sku,
                            "quantity": "1",
                            "requested_discount_pct": "0",
                            "selected_attributes": {f: row[f] for f in matched_fields},
                        },
                    ],
                }
                for idx, row in enumerate(rows[:3], start=1)
            ]
        },
    }

    for fname, doc in files.items():
        (output_dir / fname).write_text(json.dumps(doc, indent=2), encoding="utf-8")

    plan = build_mapping_plan(output_dir, family_filter=family)
    return RateCardIngestResult(
        estate_name=resolved_estate,
        offer_sku=sku,
        install_sku=install_sku,
        output_dir=str(output_dir),
        row_count=len(rows),
        matched_fields=matched_fields,
        mapping_plan=plan,
    )
