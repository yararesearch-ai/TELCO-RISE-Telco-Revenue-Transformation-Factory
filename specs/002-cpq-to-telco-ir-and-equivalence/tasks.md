# Tasks - Spec 002

- [x] Write `specs/002-cpq-to-telco-ir-and-equivalence/design.md` and `acceptance.md`.
- [x] Implement `src/telco_rise/mapping/cpq_to_ir.py` converting `EstateSnapshot` -> `list[TelcoOfferIR]`.
- [x] Classify Price Rules / Discount Schedules as `auto_deterministic` and `EuroConnectQCP` / `EuroConnectPricingHook` as `human_guided_proposal`.
- [x] Implement `src/telco_rise/equivalence/engine.py` computing `QuoteCalculationSnapshot` (Source CPQ vs. Target RC) and `EquivalenceReport` using `Decimal`.
- [x] Add `rise map` and `rise assure` commands to `src/telco_rise/cli/app.py`.
- [x] Add unit + CLI tests in `tests/test_mapping.py` and `tests/test_equivalence.py`.
- [x] Update `.project/CURRENT_STATE.md`, `.project/BACKLOG.md`, and `.project/SESSION_HANDOFF.md`.
