# Multi-Path Telco Migration Architecture & Implementation Plan

**Status:** Design Baseline  
**Purpose:** Concrete technical blueprint for supporting all 7 future-facing telecommunications migrations using TELCO RISE's shared hub-and-spoke architecture (`EstateGraph` + `TelcoOfferIR`).

---

## 1. Hub-and-Spoke Design Principle (Zero Duplication)

Rather than building 7 disconnected migration tools, every migration source plugs into TELCO RISE's existing canonical hub:

```text
[Source Adapters]                         [Canonical Core]                [Shared Emitters & Assurance]
 1. Salesforce CPQ + Billing (Built)  \                                  /-> PCM SFDMU Bundle (sfdmu_planner.py)
 2. SFI / Vlocity CME -> RLM          \                                 /--> RLM XML / Context (metadata_gen/)
 3. SFI Managed -> Core Comms Cloud    +--> EstateGraph + TelcoOfferIR +---> DRO & MACD Coexistence (fulfillment/)
 4. Custom / Spreadsheet CPQ -> RLM   /                                 \--> TM Forum OpenAPI / RAML / MuleSoft
 5. Multi-Org M&A Consolidation      /                                   \-> Equivalence, Twin & UI (assurance/ + web/)
 6. Legacy BSS -> Commercial Layer  /
 7. NaaS / CAMARA / Edge AI Packs  /
```

All currency/rate math stays `decimal.Decimal`, PII/secrets are scrubbed prior to external LLM calls, and deterministic parsing precedes any LLM proposal.

---

## 2. Detailed Plan by Migration Path

### Path 1: Salesforce CPQ (`SBQQ`) + Salesforce Billing -> Core Revenue Cloud (RLM + DRO)
- **Status:** Complete and verified (`Specs 001-017`, `51/51` tests passing).
- **Existing Modules:** `connectors/salesforce.py`, `discovery/scanner.py`, `discovery/code_analyzer.py`, `mapping/cpq_to_ir.py`, `metadata_gen/generator.py`, `deployment/sfdmu_planner.py`, `equivalence/engine.py`, `equivalence/live_runner.py`, `fulfillment/orchestrator.py`, `reconciliation/engine.py`.
- **Remaining Operational Step:** Validate live against connected CPQ and RLM sandboxes via `docs/LIVE_ORG_RUNBOOK.md`.

---

### Path 2 (`Spec 018`): SFI / Vlocity Communications Cloud (Managed Package) -> Core Revenue Cloud (RLM + DRO)
- **Target Operators:** B2B/Enterprise telcos migrating off `vlocity_cmt__*` managed packages onto native Core RLM (PCM, Pricing Procedures, Context Service, DRO) and Agentforce.
- **New Extraction (`src/telco_rise/connectors/sfi_extractor.py` + `discovery/loader.py`):**
  - Query read-only Vlocity EPC/OM objects (`optional=True`):
    - Catalog & Bundles: `vlocity_cmt__Catalog__c`, `vlocity_cmt__CatalogProductRelationship__c`, `vlocity_cmt__ProductChildItem__c` (PCI hierarchy & min/max/default cardinality).
    - Types & Attributes: `vlocity_cmt__ObjectClass__c`, `vlocity_cmt__ObjectFieldAttribute__c`, `vlocity_cmt__AttributeAssignment__c`, `vlocity_cmt__Picklist__c`.
    - Pricing & Rules: `vlocity_cmt__PriceListEntry__c`, `vlocity_cmt__PricingElement__c`, `vlocity_cmt__ContextRule__c`, `vlocity_cmt__Rule__c`, `vlocity_cmt__CalculationMatrix__c`.
    - Decomposition & OM: `vlocity_cmt__DecompositionRelationship__c`, `vlocity_cmt__OrchestrationPlanDefinition__c`, `vlocity_cmt__OrchestrationItemDefinition__c`.
- **Canonical Adapter (`src/telco_rise/mapping/sfi_to_ir.py`):**
  - Translate `ObjectClass` -> PCM `ProductClassification`, `ProductChildItem` -> `OfferComponentIR`, `AttributeAssignment` -> `AttributeIR`, `PriceListEntry` -> `SellingModelIR`, `CalculationMatrix` -> `DecisionMatrixDefinition`, and `ContextRule` -> `ConstraintIR` / `PricingRuleIR`.
- **OM -> DRO & OmniStudio Modernisation (`src/telco_rise/fulfillment/sfi_om_to_dro.py`, `discovery/omnistudio_analyzer.py`):**
  - Map Vlocity `DecompositionRelationship` rules into Revenue Cloud DRO `FulfillmentStep` DAGs and classify `OmniProcess` / `IntegrationProcedure` / `DataRaptor` components into RLM Configurator / Pricing Procedure / Integration Procedure dispositions.
- **Equivalence & UI:**
  - Extend `live_runner.py` with `SfiCartAdapter` calling Industries Cart API (`getCartsProducts`) alongside RLM Sales Transaction API; add `synthetic-data/sfi-enterprise/` synthetic fixture + `tests/test_sfi_migration.py`.

---

### Path 3 (`Spec 019`): SFI Managed Package -> Salesforce Communications Cloud on Core / Standard OmniStudio Runtime
- **Target Operators:** Converged B2C/mobile operators keeping Communications Cloud EPC/OM capabilities while moving off legacy `vlocity_cmt` managed-package runtimes onto Industries Core + Standard OmniStudio runtime.
- **Gap & Implementation:**
  - Add `src/telco_rise/modernisation/sfi_core_runtime.py`:
    - Scan managed-package references (`vlocity_cmt__*`, custom Visualforce/Aura/Apex overrides, Classic OmniScript runtime flags).
    - Check readiness against Core OmniStudio migration prerequisites (`StandardOmniStudioRuntime`, DataRaptor/OmniMapper compatibility, FlexCard/LWC compilation).
    - Emit phased coexistence & cutover checklist (`migration-packs/sfi-managed-to-core/pack.json`) integrating with `architect/generator.py` Platform Decision Gate (`§5.4`).
- **Verification:** Fixture snapshot of Vlocity OmniScripts/DataRaptors + unit/CLI tests via `rise discover` + `rise architect`.

---

### Path 4 (`Spec 020`): Homegrown / Custom CPQ & Spreadsheet Rate Cards -> Core Revenue Cloud (RLM)
- **Target Operators:** Regional FiberCos, InfraCos, TowerCos, and wholesale carriers quoting connectivity/colocation in Excel workbooks, custom Salesforce objects, or legacy Apex/Visualforce calculators.
- **New Ingestion Module (`src/telco_rise/mapping/custom_cpq_ingest.py`):**
  - Parse normalized CSV / Excel (`.xlsx` via `openpyxl` optional or `csv` stdlib first) rate cards (`Site_Zone`, `Bandwidth_Mbps`, `Term_Months`, `MRC`, `NRC`, `Carrier_Tail_Markup`) + custom Salesforce object exports (`CustomObject` field schemas from `discovery/`).
  - Auto-map spreadsheet rate matrices into `TelcoOfferIR` + `PricingRuleIR` and emit ready-to-deploy `DecisionMatrixDefinition` XML rows and `ExpressionSetDefinition` steps via `metadata_gen/`.
- **CLI & UI:**
  - Add `rise ingest-rates <file.csv> --sku <SKU> --family <Family>` writing a standardized `EstateSnapshot` directory that flows directly into `rise map`, `rise package --with-metadata`, and `rise assure`.
  - Allow uploading CSV rate cards in View `6. Migration Bundle`.

---

### Path 5 (`Spec 021`): Multi-Org / M&A Estate Consolidation -> Federated Global-Local Revenue Cloud
- **Target Operators:** Post-M&A telecom groups operating 4-10 fragmented country/BU Salesforce orgs.
- **Schema & Registry Upgrade (`schemas/estate_graph.py`, `registry/store.py`):**
  - Tag every discovered node/record with `source_org_id` and `tenant_id`.
- **Cross-Org Deduplication Engine (`src/telco_rise/mapping/federated_consolidator.py`):**
  - Compare `Product2` names, SKUs, attributes, and `CommercialRole` across N org snapshots (`discover_estate` inputs).
  - Emit a **Global-Local Catalog Plan**:
    - Global Core `TelcoOfferIR` templates (`TMF620` master catalog).
    - Country/OpCo variant overlays (`EUR` / `GBP` / localized tax & regulatory terms) as regional Decision Matrices and Context Definitions.
    - Duplicate-SKU merge table & retired SKU archive list requiring architect approval in the Registry.
- **CLI & UI:**
  - Add `rise consolidate <snapshot_dir_1> <snapshot_dir_2> ...` + duplicate/conflict cluster highlights in `2. Dependency Graph` and `3. Control Plane & Approvals`.

---

### Path 6 (`Spec 022`): Monolithic Legacy BSS Front-Office -> Composable Commercial Layer (Hybrid Bridge)
- **Target Operators:** Carriers keeping mature Amdocs, Netcracker, CSG, or SAP real-time charging/OCS/network inventory while replacing legacy CRM/order-capture UIs with Revenue Cloud (`§5.1`, `§10.2`).
- **New Bridge Generator (`src/telco_rise/architect/bss_bridge_gen.py`):**
  - Expand `metadata_gen/` OpenAPI 3.1 + RAML 1.0 + MuleSoft output beyond `TMF645` and `TMF678` to generate complete contract skeletons for the full §5.4 boundary:
    - **RC Inbound/Commercial:** `TMF620` (Catalog sync), `TMF679` (Eligibility), `TMF648` (Quote), `TMF622` (Product Order), `TMF637` (Product Inventory sync).
    - **BSS/OSS Outbound:** `TMF645` (Feasibility), `TMF641` (Service Order), `TMF638/TMF639` (Service/Resource Inventory lookup), `TMF635` (Usage summary reconciliation), `TMF678` (Billing & Invoice sync).
  - Generate synthetic contract test payloads (`contract-tests.json`) + dual-running split-horizon reconciliation checks (preventing double mutation of active contracts between legacy BSS and RLM).

---

### Path 7 (`Spec 023`): Future Monetization Migrations (NaaS / CAMARA, NetCo Splits, Edge AI & Agentic RevOps)
- **Target Operators:** Operators transitioning from static circuit/seat pricing to dynamic API/slice/consumption monetization.
- **Enhancements over existing 6 packs (`migration-packs/`):**
  1. Add **CAMARA / NaaS Quality-on-Demand & Bandwidth-on-Demand pack** (`migration-packs/naas-camara/pack.json`) modeling `USAGE_POOLED` + event-driven dynamic rating triggers (`TMF641` + `TMF635`).
  2. Extend `equivalence/engine.py` with **usage & burst rating scenarios** (pooled allowances, overage tiers, CAMARA session activation charges, wholesale NNI revenue-share splits) backed by `Decimal` fixtures.
  3. Add **Agentforce Topic & Action Blueprint Generator** (`migration-packs/agentic-sales-ops/agentforce-actions.json`) mapping guided quote creation, renewal co-terming, and Deal Desk pricing-exception approval flows to deterministic RLM APIs (`SalesTransaction`, `PricingProcedure`).

---

## 3. Shared Cross-Cutting Foundations (Required Before Production Rollout)

1. **Multi-Tenant Isolation & Encrypted Org Credentials (`Spec 024`):**
   - Add `tenant_id` / `customer_id` scoping columns across `MigrationRegistry` tables + FastAPI request context.
   - Store OAuth/Connected App references encrypted (never plaintext `.env`/git).
   - Expose **Executive** vs. **Engineering** workspace view toggle and live Execution Logs viewer (`/api/observability/events`) in `apps/web/`.
2. **Salesforce Release Compatibility Matrix (`docs/COMPATIBILITY_MATRIX.md`):**
   - Document verified Salesforce API versions (`v60.0`-`v62.0+`), required Revenue Cloud add-on licenses (`PCM`, `SalesforcePricing`, `ContextService`, `DRO`, `AssetStatePeriod`), and SFI/Industries edition requirements.

---

## 4. Recommended Implementation Sequence

| Phase | Spec | Deliverable | Business Impact |
|---|---|---|---|
| **Done** | `001-017` | CPQ + Billing -> Core Revenue Cloud (all 6 studios, 11 agents, CLI, MCP, 10-view UI, E2E) | Immediate Tier-1 B2B CPQ transformation accelerator |
| **Next 1** | `018` | SFI / Vlocity EPC + OM -> Core Revenue Cloud Adapter | Unlocks Tier-1 Operators leaving Vlocity CME |
| **Next 2** | `020` + `021` | Custom/Spreadsheet Rate Ingest + Multi-Org Federation | Unlocks FiberCos, TowerCos & M&A consolidations |
| **Next 3** | `022` + `023` | Full TMF620-TMF679 BSS Bridge + NaaS/CAMARA Usage Equivalence | Unlocks hybrid legacy-BSS modernization & NaaS growth |
| **Next 4** | `019` + `024` | SFI Managed -> Core Comms Cloud Runtime + Multi-Tenant Enterprise Hardening | Full multi-customer SaaS & B2C/converged coverage |
