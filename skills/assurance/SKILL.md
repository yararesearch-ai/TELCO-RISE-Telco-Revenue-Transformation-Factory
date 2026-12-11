---
name: assurance
description: >-
  Revenue Equivalence Engine and financial assurance protocol for CPQ-to-Revenue-Cloud migrations.
  Use when running canonical quote scenarios, investigating MRC/NRC/TCV deltas, stubbing external
  tax/FX/credit services, or generating CFO/CCO sign-off evidence.
---

# TELCO RISE Revenue Assurance Skill

## Financial Precision & Audit Rules
- Always compute and compare MRC, NRC, TCV, and line deltas using `decimal.Decimal` (`0.01` rounding), never IEEE-754 floats.
- Isolate external tax, FX, and credit checks via `ExternalServiceStubs` so equivalence deltas reflect commercial pricing logic rather than environment drift.
- Treat any `review_required` or `mismatch` delta as a release blocker until either:
  1. The target Pricing Procedure is updated and explicitly approved in the Migration Registry (`rise approve`), or
  2. The commercial variance is formally signed off with audit notes.
- Export evidence JSON (`rise assure --output ...`) for every release gate.
