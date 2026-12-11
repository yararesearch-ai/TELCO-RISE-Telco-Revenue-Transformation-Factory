# Spec 017: Complete Blueprint Parity Across All Studios, 11 Agents & Open Assets

**Status:** Completed (Verified 2026-12-11)  
**Target Milestone:** Full functional parity with `docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md`

## 1. Objectives
1. **Studio 1 & Studio 4 Code/Reporting Depth (§3.1, §6.8, §6.9, §11.1):**
   - Extend `EstateSnapshot`, `NodeKind`, `SalesforceCLIConnector`, and `scanner.py` to support LWC (`LightningComponentBundle`), Visualforce (`ApexPage`), Vlocity/Industries EPC footprints (`Catalog`, `OmniScript`, `IntegrationProcedure`), and Billing schedules (`blng__BillingRule__c` / `BillingSchedule`).
   - Add `classify_code_modernisation` (6 canonical §6.8 dispositions) and `run_salesforce_code_analyzer` (with deterministic offline fallback) in `code_analyzer.py`.
   - Add deterministic Reporting Migration planner (`reporting-migration-plan.json` & `reporting_mappings`) mapping legacy CPQ Reports & Dashboards to Revenue Cloud objects.
2. **Studio 4 Integration Scaffolding (§6.7):**
   - Extend `metadata_gen/` (`rise package --with-metadata`) to emit `tmf-bridge.raml` (`RAML 1.0`), MuleSoft XML flow with exponential retry/DLQ policy (`tmf645-feasibility-flow.xml`), DataWeave 2.0 transformation (`transform-offer.dwl`), and `contract-tests.json` alongside `tmf-bridge-openapi.json`.
3. **Studio 5 Complete 33-Scenario Library & Repo Assets (§7.2, §18):**
   - Add `ontology/telco-revenue-ontology.json` and `assurance/telecom-scenario-library.json` covering all 33 §7.2 scenarios across `Commercial` (9), `Operational` (8), `Financial` (8), and `Technical` (8).
   - Add executable `evaluate_telecom_scenario_library` in `equivalence/scenario_library.py`, exposed via `rise assure --library`, `GET /api/assurance/library`, `rise-mcp`, and Control Tower UI.
4. **Studio 6 All 6 Packs (§8.1–§8.6):**
   - Add `migration-packs/fiber-wholesale/pack.json`, `migration-packs/partner-digital-commerce/pack.json`, and `migration-packs/agentic-sales-ops/pack.json`.
   - Extend `KnowledgeIndex` to index `ontology/` and `assurance/`.
5. **All 11 LangGraph Agents (§9.1 & §9.2), 5 Migration Patterns (§10.1), & Customer Workshop Pack (§12–§14):**
   - Expand `agents/workforce.py` to orchestrate all 11 Blueprint agents under `Migration Control Tower Agent` (`Estate Discovery`, `Telco Business Analyst`, `Catalog Architect`, `Pricing Architect`, `Integration Architect`, `Data Migration`, `Apex Modernisation`, `DRO / Fulfillment`, `Testing`, `Financial Assurance`, `Migration Control Tower`).
   - Add selectable `MigrationPattern` enum (`new_business_first`, `product_family`, `customer_cohort`, `commercial_capability`, `renewal_led`, `hybrid_bridge`) to `fulfillment/`.
   - Add `workshop/` (`rise workshop`, `GET /api/workshop`, `generate_customer_workshop_pack`) delivering §12.2 6 demo moments, §13.1 MVP acceptance scorecard, and §14.1–§14.2 practice offerings/phases.
6. **Control Tower UI (`apps/web/`) & E2E Tests:**
   - Render all 11 agents + Apex modernisation + reporting migration in View `10`, 33-scenario library in View `4`, 5-pattern selector in View `7`, and Workshop Pack trigger in View `2`.
   - Verify with `ruff`, `pytest`, `svelte-check`, `vite build`, and headless Chromium Playwright E2E.
