# Spec 018: SFI / Vlocity Communications Cloud -> Core Revenue Cloud (RLM + DRO)

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 2 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Enable TELCO RISE to extract, discover, map, generate deployable RLM metadata/DRO decomposition, classify OmniStudio artifacts, and verify equivalence for operators migrating from **Salesforce Industries / Vlocity CME (`vlocity_cmt__*`)** into **Core Salesforce Revenue Cloud (RLM + DRO)**.

## 2. Deliverables
1. **Synthetic SFI Estate Fixture (`synthetic-data/sfi-enterprise/`):**
   - Representative Vlocity EPC catalog (`SFI-SDWAN-OFFER`, child specs `SFI-EDGE-APPLIANCE`, `SFI-FIBER-ACCESS`, `SFI-SASE-SEC`, plus legacy inactive SKU), `ObjectClass`, `ProductChildItem`, `AttributeAssignment`, `PriceListEntry`, `ContextRule`, `CalculationMatrix`, `DecompositionRelationship`, `OmniProcess`/`OmniDataTransform`, and `canonical_quotes.json`.
2. **SFI Read-Only Connector & Deep Discovery (`connectors/sfi_extractor.py`, `discovery/loader.py`, `discovery/scanner.py`):**
   - `SfiExtractor` querying `vlocity_cmt__*`, `OmniProcess`, and `OmniDataTransform` objects via `sf data query` with PII/token redaction.
   - `EstateSnapshot.vlocity_epc_details` loading `vlocity_epc.json` cleanly alongside existing CPQ snapshot loading.
   - Graph node/edge builders emitting `NodeKind.VLOCITY_EPC` and relational edges for PCIs, Calculation Matrices, Context Rules, Decomposition Relationships, and OmniStudio components.
3. **SFI Adapters (`mapping/sfi_to_ir.py`, `fulfillment/sfi_om_to_dro.py`, `discovery/omnistudio_analyzer.py`):**
   - `map_sfi_to_ir` transforming ObjectClass/PCI/AttributeAssignment/PriceListEntry/ContextRule/CalculationMatrix into `TelcoOfferIR`.
   - `map_sfi_decomposition_to_dro` translating Vlocity OM `DecompositionRelationship` + orchestration steps into Revenue Cloud DRO `FulfillmentStep` plans.
   - `analyze_omnistudio_components` classifying OmniScripts, Integration Procedures, and DataRaptors into Core Revenue Cloud dispositions.
   - Shared `map_estate_to_ir` dispatcher wired into `build_mapping_plan`, `architect/generator.py`, and `fulfillment/orchestrator.py`.
4. **Equivalence & Live SFI Cart Hook (`equivalence/engine.py`, `equivalence/live_runner.py`, `cli/app.py`):**
   - Support SFI `CalculationMatrix` + `PriceListEntry` + `ContextRule` evaluation in `evaluate_quote_snapshot`.
   - Add `build_sfi_cart_payload` & `source_engine="sfi"` on `LiveDualOrgRunner`.
   - Add `--source-type auto|cpq|sfi` on `rise discover --org`.
5. **Automated Tests (`tests/test_sfi_migration.py`)** covering extraction, graph discovery, IR mapping, DRO decomposition, OmniStudio classification, RLM metadata generation, equivalence, and CLI workflows.
