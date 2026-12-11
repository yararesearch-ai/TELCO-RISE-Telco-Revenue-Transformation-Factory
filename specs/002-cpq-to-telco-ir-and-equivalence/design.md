# Design - Spec 002: CPQ-to-TelcoOfferIR Mapper & Revenue Equivalence Engine

## 1. Module Layout

```text
src/telco_rise/
├── mapping/
│   ├── __init__.py
│   └── cpq_to_ir.py        # EstateSnapshot -> list[TelcoOfferIR] + RevenueCloudMappingPlan
├── equivalence/
│   ├── __init__.py
│   └── engine.py           # QuoteScenario -> Source CPQ vs. Target RC snapshots + EquivalenceReport
└── cli/app.py              # Adds `rise map` and `rise assure`
```

## 2. CPQ → `TelcoOfferIR` Mapping (`cpq_to_ir.py`)

### Offer & Bundle Construction
- Filter `products.json` to active SKUs (unless `include_inactive=True`) and optional `family_filter`.
- Identify parent bundles by matching `SBQQ__ConfiguredSKU__c` in `features_and_options.json`.
- Attach child `OfferComponentIR` entries with inferred `CommercialRole` and TM Forum SID technical service tag (e.g., `CFS_MANAGED_CPE`, `CFS_DDOS_MITIGATION`, `CFS_STATIC_IP_BLOCK`, `CFS_SERVICE_SLA`, `CFS_FIBER_INSTALLATION`).
- Convert `ListPrice` into `Decimal` (`quantize("0.01")`) inside `SellingModelIR` (`TERM_MONTHLY`, `EVERGREEN_MONTHLY`, or `ONE_TIME`).

### Rule Classification (`AutomationTier`)
- **Deterministic (`auto_deterministic`):**
  - `SBQQ__PriceRule__c` (without custom JS/Apex dependencies) → `PricingRuleIR` targeting `Pricing Procedure + Decision Matrix` or `Expression Set`.
  - `SBQQ__DiscountSchedule__c` → `PricingRuleIR` targeting `Volume / Tiered Adjustment Pricing Element`.
  - Active `SBQQ__ProductRule__c` → `ConstraintIR` (`Selection` → `AUTO_SELECTS`, `Validation` → `REQUIRES` / `EXCLUDES`).
- **Human-Guided (`human_guided_proposal`):**
  - `SBQQ__CustomScript__c` (QCP JS) and customer `ApexClass` hooks referenced by an offer's SKUs → `PricingRuleIR` flagged `human_guided_proposal` so architects must review and approve target Pricing Procedures before equivalence cutover.

### Revenue Cloud PCM Target Projection
`build_mapping_plan(snapshot, family_filter)` produces a structured `RevenueCloudMappingPlan` containing:
- `offers`: `list[TelcoOfferIR]`
- `pcm_products`, `selling_models`, `attribute_definitions`, `pricing_procedures`
- `human_review_items`: Explicit list of `human_guided_proposal` rules requiring sign-off.

## 3. Revenue Equivalence Engine (`engine.py`)

All monetary calculations use `decimal.Decimal` rounded to `0.01` (`ROUND_HALF_UP`).

### Source CPQ Evaluator (`evaluate_source_cpq`)
1. Resolves base product `ListPrice` from `products.json` and lookup-driven rate adjustments (e.g., `Bandwidth_Mbps__c` + `Region_Zone__c` rate matrix).
2. Evaluates `DiscountSchedule` volume slabs (`1–4: 0%`, `5–19: 12%`, `20+: 22%`) and requested discount.
3. Evaluates declarative Price Rules (e.g., `36-Month Term Installation Waiver`: 100% NRC discount when `term_months >= 36` and `site_count >= 5`).
4. Evaluates QCP JS business logic (`EuroConnectQCP`: `Site_Distance_Km__c > 10` adds `(distance - 10) * 85.00` NRC surcharge per unit on `EC-NRC-INSTALL`; `Strategic` 36m DIA enforces `850.00` MRC unit floor).

### Target Revenue Cloud Evaluator (`evaluate_target_revenue_cloud`)
1. Evaluates all `auto_deterministic` mapped PCM prices, Decision Matrix lookups, Volume Tier adjustments, and Term Waiver procedures.
2. Only evaluates `human_guided_proposal` QCP logic (such as `a0QEC0000001001`) if its rule ID is included in `approved_proposal_ids`.
3. **Why:** Unapproved QCP logic surfaces deterministically as an exact currency delta (`REVIEW_REQUIRED` when human-guided rules affect a line, or `MISMATCH`), proving the Assurance Engine catches revenue leakage before production cutover. Approving the proposal produces `MATCHED` (`0.00` delta).
