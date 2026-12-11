# Spec 022: Legacy Monolithic BSS -> Composable Commercial Layer (Full TMF620-TMF679 Bridge)

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 6 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Allow operators keeping legacy Amdocs, Netcracker, CSG, or SAP real-time charging/OSS/billing to deploy Salesforce Revenue Cloud as a clean Commercial Layer talking over complete TM Forum Open API contracts (`TMF620` through `TMF679`) with split-horizon dual-write guards.

## 2. Deliverables
1. **BSS Bridge Generator (`src/telco_rise/architect/bss_bridge_gen.py`):**
   - `generate_bss_bridge_contracts(snapshot, output_dir)` emitting:
     - Complete `OpenAPI 3.1` (`tmf-bridge-openapi.json`) and `RAML 1.0` (`tmf-bridge.raml`) specs covering all 11 TMF endpoints (`TMF620`, `TMF679`, `TMF648`, `TMF651`, `TMF622`, `TMF637`, `TMF645`, `TMF641`, `TMF638`, `TMF639`, `TMF635`, `TMF678`).
     - Split-horizon dual-write guard specification (`mulesoft/split-horizon-guard.json`) preventing conflicting mutations between legacy BSS and Revenue Cloud.
     - Multi-API contract assertion suite (`mulesoft/contract-tests.json`).
2. **Metadata Generator Integration (`metadata_gen/generator.py`):** Reuse `generate_bss_bridge_contracts` cleanly with zero duplication.
3. **CLI Integration (`rise architect --bridge-dir`).**
