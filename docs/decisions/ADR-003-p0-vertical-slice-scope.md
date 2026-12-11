# ADR-003: Scope 90-Day MVP to a P0 Enterprise Connectivity Vertical Slice

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
The full TELCO RISE vision spans six studios, 11 agent roles, Digital Migration Twin, TM Forum API generation, DRO orchestration, billing reconciliation, and Private 5G/IoT innovation. Attempting all six simultaneously in 90 days risks delivering shallow prototypes without end-to-end proof.

## Decision
Restrict the 90-day MVP strictly to the **P0 vertical slice** for one **Enterprise Connectivity** product family (`EuroConnect Telecom` synthetic baseline first):
1. Read-only CPQ/QCP estate discovery & dependency graph (`rise discover`).
2. Deterministic CPQ → `TelcoOfferIR` → Revenue Cloud mapping (`rise map`).
3. Repeatable single-family sandbox deployment & Migration Registry.
4. Canonical Quote & Pricing Equivalence runner (`rise assure`).
5. Unified SvelteKit control tower combining executive value & engineering backlog.

Defer automated Architecture Generator, full Digital Twin, DRO decomposition, billing reconciliation, and P1/P2 packs to Days 91+.

## Consequences
- Every P0 milestone yields working, testable software against `synthetic-data/euroconnect/`.
- Agents must not build P1/P2 features unless explicitly prioritized in `.project/BACKLOG.md`.
