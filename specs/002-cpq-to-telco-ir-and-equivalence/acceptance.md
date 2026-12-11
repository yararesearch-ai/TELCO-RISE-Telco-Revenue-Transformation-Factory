# Acceptance Criteria - Spec 002

- [x] `map_cpq_to_ir(snapshot, family_filter="Enterprise Connectivity")` excludes inactive legacy SKUs (`EC-LEGACY-ISDN`) and unrelated families (`EC-SDWAN-BASE`).
- [x] Bundle parent `EC-DIA-BASE` includes all 5 child `OfferComponentIR` items (`EC-CPE-RTR`, `EC-SEC-DDOS`, `EC-NET-STATICIP`, `EC-SLA-GOLD`, `EC-NRC-INSTALL`) with `Decimal` base prices.
- [x] Declarative Price Rules and Discount Schedules are tagged `auto_deterministic`; `EuroConnectQCP` and `EuroConnectPricingHook` are tagged `human_guided_proposal`.
- [x] `evaluate_equivalence` uses `Decimal` for all MRC, NRC, TCV, and delta values (no `float` arithmetic).
- [x] Running `canonical_quotes.json` *without* approving `EuroConnectQCP` flags `EC-SCEN-001` with the exact `-425.00` NRC delta (`review_required`) while `EC-SCEN-002` matches (`0.00` delta).
- [x] Running `canonical_quotes.json` *with* approved `EuroConnectQCP` proposal (`--apply-proposals`) achieves `matched` (`0.00` delta across MRC, NRC, TCV) on both scenarios.
- [x] `rise map` and `rise assure` CLI commands support `--family`, `--output`, and `--json`, and pass `pytest` and `ruff`.
