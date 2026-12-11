"""Live dual-org quote equivalence runner via `sf` CLI / Salesforce Connect APIs."""

import json
import shutil
import subprocess
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from telco_rise.equivalence.engine import ScenarioAssuranceOutcome
from telco_rise.schemas.equivalence import (
    EquivalenceReport,
    EquivalenceStatus,
    LineCalculation,
    LineDiff,
    QuoteCalculationSnapshot,
    QuoteEngine,
    QuoteScenario,
)

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]
TWO_PLACES = Decimal("0.01")


class LiveOrgEquivalenceError(RuntimeError):
    """Raised when live org quote execution via `sf` fails."""


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _default_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


def build_rlm_sales_transaction_payload(scenario: QuoteScenario) -> dict[str, Any]:
    """Build a Salesforce Revenue Cloud `/connect/rev/sales-transaction/actions/place` payload."""
    return {
        "pricingPref": "System",
        "configurationPref": {"configurationMethod": "Skip"},
        "graph": {
            "graphId": scenario.scenario_id,
            "records": [
                {
                    "referenceId": "quoteRef",
                    "record": {
                        "attributes": {"type": "Quote", "method": "POST"},
                        "Name": scenario.name,
                        "CurrencyIsoCode": scenario.currency,
                        "SubscriptionTerm": scenario.term_months,
                    },
                },
                *[
                    {
                        "referenceId": f"qli_{idx}",
                        "record": {
                            "attributes": {"type": "QuoteLineItem", "method": "POST"},
                            "QuoteId": "@{quoteRef.id}",
                            "ProductCode": line.sku,
                            "Quantity": str(line.quantity),
                            "Discount": str(line.requested_discount_pct),
                            "Attributes": line.selected_attributes,
                        },
                    }
                    for idx, line in enumerate(scenario.lines, start=1)
                ],
            ],
        },
    }


def build_sfi_cart_payload(scenario: QuoteScenario) -> dict[str, Any]:
    """Build a normalized SFI / Industries Cart API payload (`CPQAppHandler`)."""
    return {
        "cartName": scenario.name,
        "currencyCode": scenario.currency,
        "items": [
            {
                "itemId": line.sku,
                "quantity": int(Decimal(line.quantity)),
                "attributes": line.selected_attributes,
            }
            for line in scenario.lines
        ],
    }


def build_cpq_quote_payload(scenario: QuoteScenario) -> dict[str, Any]:
    """Build a normalized CPQ QuoteModel API payload for `SBQQ.ServiceRouter`."""
    return {
        "scenarioId": scenario.scenario_id,
        "currencyIsoCode": scenario.currency,
        "subscriptionTerm": scenario.term_months,
        "siteCount": scenario.site_count,
        "lines": [
            {
                "productCode": line.sku,
                "quantity": str(line.quantity),
                "additionalDiscountPct": str(line.requested_discount_pct),
                "attributes": line.selected_attributes,
            }
            for line in scenario.lines
        ],
    }


class LiveDualOrgRunner:
    """Executes canonical scenarios against live Source CPQ and Target Revenue Cloud orgs."""

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner or _default_runner

    def _invoke_rest_action(
        self,
        org_alias: str,
        endpoint: str,
        body: dict[str, Any],
    ) -> dict[str, Any]:
        if self._runner is _default_runner and shutil.which("sf") is None:
            raise LiveOrgEquivalenceError(
                "Salesforce CLI (`sf`) not found on PATH for live dual-org equivalence."
            )
        proc = self._runner(
            [
                "sf",
                "api",
                "request",
                "rest",
                endpoint,
                "--target-org",
                org_alias,
                "--method",
                "POST",
                "--body",
                json.dumps(body),
            ]
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise LiveOrgEquivalenceError(f"sf api request failed on {org_alias}: {detail}")
        return json.loads(proc.stdout)

    def _parse_snapshot(
        self,
        engine: QuoteEngine,
        scenario: QuoteScenario,
        response: dict[str, Any],
    ) -> QuoteCalculationSnapshot:
        total_mrc = _q(Decimal(str(response.get("totalMrc", "0.00"))))
        total_nrc = _q(Decimal(str(response.get("totalNrc", "0.00"))))
        total_tcv = _q(
            Decimal(str(response.get("totalTcv", total_mrc * scenario.term_months + total_nrc)))
        )
        eff_disc = _q(Decimal(str(response.get("effectiveDiscountPct", "0.00"))))
        lines = [
            LineCalculation(
                sku=item["sku"],
                mrc=_q(Decimal(str(item.get("mrc", "0.00")))),
                nrc=_q(Decimal(str(item.get("nrc", "0.00")))),
                applied_rules=item.get("appliedRules", []),
            )
            for item in response.get("lines", [])
        ]
        return QuoteCalculationSnapshot(
            engine=engine,
            total_mrc=total_mrc,
            total_nrc=total_nrc,
            total_tcv=total_tcv,
            effective_discount_pct=eff_disc,
            line_breakdown=lines,
        )

    def evaluate_live_scenario(
        self,
        scenario: QuoteScenario,
        *,
        source_org: str,
        target_org: str,
        tolerance_amount: Decimal = Decimal("0.01"),
        source_engine: str = "cpq",
    ) -> ScenarioAssuranceOutcome:
        """Execute `scenario` on both orgs and diff resulting MRC/NRC/TCV with Decimal."""
        if source_engine.lower() == "sfi":
            source_endpoint = "/services/apexrest/vlocity_cmt/v2/cpq/carts"
            source_payload = build_sfi_cart_payload(scenario)
        else:
            source_endpoint = "/services/apexrest/rise/v1/cpq-quote-eval"
            source_payload = build_cpq_quote_payload(scenario)

        cpq_resp = self._invoke_rest_action(source_org, source_endpoint, source_payload)
        rlm_resp = self._invoke_rest_action(
            target_org,
            "/services/data/v62.0/connect/rev/sales-transaction/actions/place",
            build_rlm_sales_transaction_payload(scenario),
        )

        src = self._parse_snapshot(QuoteEngine.SOURCE_CPQ, scenario, cpq_resp)
        tgt = self._parse_snapshot(QuoteEngine.TARGET_REVENUE_CLOUD, scenario, rlm_resp)

        mrc_delta = _q(tgt.total_mrc - src.total_mrc)
        nrc_delta = _q(tgt.total_nrc - src.total_nrc)
        tcv_delta = _q(tgt.total_tcv - src.total_tcv)

        tgt_by_sku = {line.sku: line for line in tgt.line_breakdown}
        diffs: list[LineDiff] = []
        for s_line in src.line_breakdown:
            t_line = tgt_by_sku.get(s_line.sku)
            if not t_line:
                diffs.append(
                    LineDiff(
                        sku=s_line.sku,
                        mrc_delta=-s_line.mrc,
                        nrc_delta=-s_line.nrc,
                        reason="SKU missing from Target Revenue Cloud transaction response.",
                    )
                )
                continue
            lm = _q(t_line.mrc - s_line.mrc)
            ln = _q(t_line.nrc - s_line.nrc)
            if lm != Decimal("0.00") or ln != Decimal("0.00"):
                diffs.append(
                    LineDiff(
                        sku=s_line.sku,
                        mrc_delta=lm,
                        nrc_delta=ln,
                        reason="Live org pricing divergence detected.",
                    )
                )

        if (
            mrc_delta == Decimal("0.00")
            and nrc_delta == Decimal("0.00")
            and tcv_delta == Decimal("0.00")
        ):
            status = EquivalenceStatus.MATCHED
        elif (
            abs(mrc_delta) <= tolerance_amount
            and abs(nrc_delta) <= tolerance_amount
            and abs(tcv_delta) <= tolerance_amount
        ):
            status = EquivalenceStatus.WITHIN_TOLERANCE
        else:
            status = EquivalenceStatus.MISMATCH

        report = EquivalenceReport(
            scenario_id=scenario.scenario_id,
            tolerance_amount=tolerance_amount,
            status=status,
            mrc_delta=mrc_delta,
            nrc_delta=nrc_delta,
            tcv_delta=tcv_delta,
            line_diffs=diffs,
        )
        return ScenarioAssuranceOutcome(
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.name,
            source_snapshot=src,
            target_snapshot=tgt,
            report=report,
        )
