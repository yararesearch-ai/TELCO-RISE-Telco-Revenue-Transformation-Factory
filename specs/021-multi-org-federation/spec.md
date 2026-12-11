# Spec 021: Multi-Org & M&A Estate Consolidation -> Federated Global-Local Revenue Cloud

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 5 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Enable post-M&A telco groups operating multiple fragmented Salesforce orgs to compare N estate snapshots, deduplicate overlapping SKUs into a **Global `TMF620` PCM Master Catalog**, preserve country/OpCo pricing overlays, and flag duplicate conflicts for architect approval.

## 2. Deliverables
1. **Node Origin Tagging (`src/telco_rise/schemas/estate_graph.py`):**
   - Add optional `source_org_id: str | None = None` on `EstateNode`.
2. **Federated Consolidation Engine (`src/telco_rise/mapping/federated_consolidator.py`):**
   - `consolidate_multi_org_estates(source_dirs, family_filter)` producing `FederatedConsolidationPlan`:
     - `global_master_offers`, `duplicate_clusters`, `local_rate_overlays`, `retired_candidates`.
3. **CLI, API & MCP (`rise consolidate`, `POST /api/consolidate`, `consolidate_multi_org_estates_tool`) & UI (`5. Target Architecture`).**
4. **Automated Tests (`tests/test_custom_ingest_and_federation.py`).**
