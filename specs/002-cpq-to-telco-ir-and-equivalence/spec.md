# Spec 002: CPQ-to-TelcoOfferIR Mapper & Revenue Equivalence Engine

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-006` (`rise map`), `F-007` (`rise assure`)

## Goal
1. Transform discovered `Enterprise Connectivity` CPQ snapshot data into vendor-neutral `TelcoOfferIR` artifacts and proposed Revenue Cloud PCM / Pricing Procedure mappings (`src/telco_rise/mapping/` + `rise map`).
2. Execute `canonical_quotes.json` scenarios through deterministic Source CPQ and Target Revenue Cloud calculators, comparing MRC, NRC, and TCV using `Decimal` precision (`src/telco_rise/equivalence/` + `rise assure`).

## Non-Goals
- Live Salesforce sandbox deployment (covered in Migration Registry & Orchestrator).
- Multi-currency / external tax API calls (stubbed via `ExternalServiceStubs`).
