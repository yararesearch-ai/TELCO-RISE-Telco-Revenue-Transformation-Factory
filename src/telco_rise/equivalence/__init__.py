"""Deterministic Revenue Equivalence Engine comparing CPQ vs. Revenue Cloud quotes."""

from telco_rise.equivalence.engine import (
    AssuranceRunResult,
    evaluate_equivalence,
    evaluate_quote_snapshot,
    load_canonical_scenarios,
    run_assurance_suite,
)

__all__ = [
    "AssuranceRunResult",
    "evaluate_equivalence",
    "evaluate_quote_snapshot",
    "load_canonical_scenarios",
    "run_assurance_suite",
]
