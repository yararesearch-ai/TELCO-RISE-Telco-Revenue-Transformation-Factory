# ADR-004: Deterministic Parsing vs. Human-Guided AI Rule Proposals & Financial Precision

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
Salesforce CPQ implementations mix declarative configuration (Products, Features, Options, Discount Schedules, simple Price Rules) with imperative code (JavaScript QCP scripts, custom Apex plugins, complex lookup triggers). Treating all rules as "auto-translated by LLM" creates unacceptable financial and compliance risk.

## Decision
1. **Two-tier automation classification (`AutomationTier`):**
   - `auto_deterministic`: Standard catalog hierarchies, Discount Schedules, Lookup Queries, and declarative Price Rules mapped via deterministic templates.
   - `human_guided_proposal`: QCP JavaScript hooks and custom Apex logic - parsed deterministically for dependencies, summarised for commercial intent, and flagged `redesign_for_rc` pending architect approval.
2. **Financial & Data Governance:**
   - All monetary, quantity, rate, and delta fields MUST use `decimal.Decimal`.
   - Customer PII and sensitive commercial terms must be redacted prior to any external LLM call, and equivalence sign-off relies solely on deterministic scenario diffs - never LLM confidence.

## Consequences
- Safe, auditable migration evidence for CFO/CCO stakeholders.
- Slightly more upfront schema structure (`TelcoOfferIR` and `EquivalenceReport`), already enforced in `src/telco_rise/schemas/`.
