"""Deterministic Revenue Equivalence Engine comparing CPQ vs. Revenue Cloud quotes."""

from telco_rise.equivalence.engine import (
    AssuranceRunResult,
    evaluate_equivalence,
    evaluate_quote_snapshot,
    load_canonical_scenarios,
    run_assurance_suite,
)
from telco_rise.equivalence.live_runner import (
    LiveDualOrgRunner,
    LiveOrgEquivalenceError,
    build_cpq_quote_payload,
    build_rlm_sales_transaction_payload,
    build_sfi_cart_payload,
)
from telco_rise.equivalence.scenario_library import (
    LibraryScenarioOutcome,
    TelecomScenarioLibraryReport,
    evaluate_telecom_scenario_library,
)

__all__ = [
    "AssuranceRunResult",
    "LibraryScenarioOutcome",
    "LiveDualOrgRunner",
    "LiveOrgEquivalenceError",
    "TelecomScenarioLibraryReport",
    "build_cpq_quote_payload",
    "build_rlm_sales_transaction_payload",
    "build_sfi_cart_payload",
    "evaluate_equivalence",
    "evaluate_quote_snapshot",
    "evaluate_telecom_scenario_library",
    "load_canonical_scenarios",
    "run_assurance_suite",
]
