# TELCO RISE - Technical Architecture & Core Schemas

This document defines the implementation architecture, upstream dependency pin, and the three foundational schemas shared across `discovery`, `transformation`, `equivalence`, `cli`, `mcp`, and the web control tower.

---

## 1. Upstream Pin: `SalesforceLabs/revenue-cloud-foundations`

Based on inspection of [SalesforceLabs/revenue-cloud-foundations](https://github.com/SalesforceLabs/revenue-cloud-foundations):

| Aspect | Verified Findings | TELCO RISE Usage & Governance |
|---|---|---|
| **Licence** | `Apache-2.0` | Compatible with maintaining TELCO RISE as a separate downstream repository. Verify customer org entitlements separately. |
| **Skill Packs** | `.cursor/skills/`, `.claude/skill-manifest.yml` (supports Cursor, Claude Code, Codex, GitHub Copilot) | Consumed as upstream Revenue Cloud implementation skills alongside TELCO RISE domain skills in `skills/`. |
| **Org & Build Harness** | `cumulusci.yml`, `orgs/*.json`, `sf` CLI | Reference for scratch-org features/settings (`RevenueLifecycleManagement`, `ProductCatalogManagement`, `SalesforcePricing`, `ContextService`, `DynamicRevenueOrchestrator`). |
| **BRE & Pricing Toolkits** | `scripts/expression_sets/`, `scripts/decision_tables/` | Reference patterns for inspecting, tracing, and deploying Expression Sets, Pricing Procedures, and materialized Decision Tables. |
| **Catalog Datasets** | `datasets/` (e.g., `qb-pcm`, SFDMU data plans, `extract_qb_pcm_data`) | Reference SObject plans for Revenue Cloud Product Catalog Management (PCM) data loads. |

### Pinning Policy
- Keep `SalesforceLabs/revenue-cloud-foundations` external (vendor/submodule or CI-pinned release tag/commit SHA in `upstream/revenue-cloud-foundations.lock`), never forked as the core product repo.
- Run local `sf` CLI and Python (`uv`) toolchains directly without requiring Docker/devcontainers.
- **Note on current workspace:** This environment ran offline without cloning the upstream GitHub repo directly; run `git ls-remote https://github.com/SalesforceLabs/revenue-cloud-foundations.git HEAD` on a networked machine to record the exact commit SHA in `upstream/foundations-pin.json`.

---

## 2. Package Architecture (Shared Core)

All interfaces (`rise` CLI, FastAPI backend, `rise-mcp`) import a single typed core package (`telco_rise`) managed with `uv`:

```text
src/telco_rise/
├── schemas/          # Pydantic v2 contracts (Estate Graph, Telco IR, Quote Equivalence)
├── discovery/        # Read-only CPQ/QCP/Apex/Flow scanner & dependency graph builder
├── cli/              # `rise` Typer CLI (`rise discover`, etc.)
└── (Phase 2) mapping/, equivalence/, mcp/, api/
```

---

## 3. Core Schemas

All three schemas live in `src/telco_rise/schemas/` as strict Pydantic v2 models using `Decimal` for all currency/quantity/rate values.

### Schema 1: Estate Graph (`EstateGraph`)
Represents the discovered source Salesforce CPQ estate as a typed directed graph for dependency analysis, complexity scoring, and migration wave planning.

- **Node (`EstateNode`)**:
  - `id`: Stable deterministic identifier (e.g. `product:EC-DIA-BASE`, `price_rule:PR-BW-TIER`, `qcp:QCP-SITE-SURCHARGE`)
  - `kind`: `Product` | `ProductFeature` | `ProductOption` | `ProductRule` | `PriceRule` | `DiscountSchedule` | `LookupQuery` | `QCP` | `ApexClass` | `Flow` | `Integration`
  - `name`, `source_object` (`SBQQ__ProductRule__c`, `SBQQ__CustomScript__c`, etc.), `source_id`
  - `family`: Optional product family (`Enterprise Connectivity`, `Managed Services`, etc.)
  - `active`: `bool`
  - `complexity_score`: `int` (1–100)
  - `disposition`: `migrate_minimal` | `redesign_for_rc` | `retire_or_consolidate` | `coexist_temporarily`
  - `target_rc_capability`: e.g. `PCM Product & Classification`, `Pricing Procedure + Decision Matrix`, `Context Definition`
  - `attributes`: Metadata dict (must be PII-redacted before any LLM call)
- **Edge (`EstateEdge`)**:
  - `source_id`, `target_id`
  - `relation`: `CONTAINS_FEATURE` | `HAS_OPTION` | `CONSTRAINS` | `PRICES` | `DISCOUNTS` | `QUERIES` | `EXECUTES_QCP` | `CALLS_APEX` | `TRIGGERS_FLOW` | `INTEGRATES_WITH`
  - `evidence`: Short deterministic reference (e.g. `SBQQ__PriceAction__c.SBQQ__Rule__c`)
- **Summary (`EstateSummary`)**:
  - Counts by `kind`, counts by `disposition`, connected migration clusters (components that must migrate together), and average complexity.

### Schema 2: Telco Migration Intermediate Representation (`TelcoOfferIR`)
Decouples source `SBQQ__*` data models from target Revenue Cloud PCM / Pricing Procedure metadata so catalog and pricing transformations are testable and deterministic before org deployment.

- **Commercial Offer (`TelcoOfferIR`)**:
  - `offer_id`, `sku`, `name`, `product_family`, `commercial_role` (`base_connectivity` | `managed_cpe` | `security_addon` | `installation_nrc` | `sla_tier`)
  - `selling_models`: List of `SellingModelIR` (`evergreen_monthly`, `term_monthly`, `one_time`, `usage_pooled`)
  - `attributes`: List of `AttributeIR` (e.g., `bandwidth_mbps`, `redundancy_mode`, `region_zone`, `ip_block_size`)
  - `child_components`: List of `OfferComponentIR` (min/max cardinality, required vs. optional, technical fulfillment service tag)
  - `pricing_rules`: List of `PricingRuleIR` (tier tables, location multipliers, commitment discounts, `automation_tier`: `auto_deterministic` | `human_guided_proposal`, plus `source_refs`)
  - `constraint_rules`: List of `ConstraintIR` (requires, excludes, auto-selects)

### Schema 3: Canonical Quote Scenario & Equivalence (`QuoteScenario` & `EquivalenceReport`)
Drives the **Revenue Equivalence Engine** (§7.1) across source CPQ and target Revenue Cloud without leaking float rounding errors or external service drift.

- **Input (`QuoteScenario`)**:
  - `scenario_id`, `name`, `customer_segment`, `currency` (ISO 4217), `term_months` (`int`), `site_count` (`int`)
  - `stubbed_external_services`: Flags/values for `tax_rate`, `fx_rate`, `credit_approved` (isolating pricing logic from external calls)
  - `lines`: List of `ScenarioLine` (`sku`, `quantity`, `selected_attributes`, `requested_discount_pct`)
- **Calculated Snapshot (`QuoteCalculationSnapshot`)**:
  - `engine`: `source_cpq` | `target_revenue_cloud`
  - `total_mrc` (`Decimal`), `total_nrc` (`Decimal`), `total_tcv` (`Decimal`), `effective_discount_pct` (`Decimal`)
  - `line_breakdown`: Per-line `mrc`, `nrc`, `applied_rules`
- **Equivalence Result (`EquivalenceReport`)**:
  - `scenario_id`, `tolerance_amount` (`Decimal`), `status` (`matched` | `within_tolerance` | `mismatch` | `review_required`)
  - `mrc_delta` (`Decimal`), `nrc_delta` (`Decimal`), `tcv_delta` (`Decimal`)
  - `line_diffs`: List of specific rule/charge discrepancies with human sign-off metadata.
