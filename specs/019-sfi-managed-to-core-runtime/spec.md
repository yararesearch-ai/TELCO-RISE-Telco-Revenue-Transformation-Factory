# Spec 019: SFI Managed Package -> Core Communications Cloud & Standard OmniStudio Runtime

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 3 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Support converged telco operators keeping Salesforce Communications Cloud EPC/OM capabilities while migrating off legacy `vlocity_cmt` managed packages onto **Salesforce Industries Core + Standard OmniStudio Runtime** alongside Hybrid Bridge coexistence with Core RLM.

## 2. Deliverables
1. **Runtime Modernisation Assessor (`src/telco_rise/modernisation/sfi_core_runtime.py`):**
   - `assess_sfi_managed_to_core_runtime(snapshot)` analyzing `vlocity_cmt__*` EPC objects and `omnistudio_components` (`OmniScript`, `IntegrationProcedure`, `DataRaptor`) for Standard OmniStudio Runtime readiness, DataRaptor/OmniMapper dependencies, and phased Hybrid Bridge coexistence.
2. **SFI Managed-to-Core Pack (`migration-packs/sfi-managed-to-core/pack.json`).**
3. **CLI & API Wiring (`rise modernize-sfi`, `GET /api/modernise/sfi-core`).**
