# Spec 023: Future Monetization (NaaS / CAMARA, Usage Equivalence & Agentforce Blueprint)

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 7 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Extend Studio 6 (`RISE Innovate`) and Studio 5 (`RISE Assure`) beyond static circuits to support dynamic NaaS / CAMARA Quality-on-Demand consumption pricing and governed Agentforce sales-ops action blueprints.

## 2. Deliverables
1. **NaaS / CAMARA Pack (`migration-packs/naas-camara/pack.json`):**
   - Network-as-a-Service & CAMARA QoD / Bandwidth-on-Demand offer (`EC-NAAS-CAMARA`) with `usage_pooled` selling model and `TMF641`/`TMF635`/`TMF648` alignment.
2. **Agentforce Topic & Action Blueprint (`migration-packs/agentic-sales-ops/agentforce-actions.json`):**
   - Structured topic/action mappings connecting Agentforce (`GuidedConnectivityQuote`, `ProactiveRenewalCoTerm`, `DealDeskPricingException`) to deterministic RLM endpoints.
3. **Decimal Usage / Burst Rating Equivalence (`schemas/equivalence.py`, `equivalence/engine.py`):**
   - Support optional `usage_units`, `included_pool_units`, and `overage_unit_rate` on `QuoteLine` so pooled NaaS/IoT consumption & CAMARA burst overages evaluate deterministically with exact `Decimal` math.
4. **Tests (`tests/test_bss_bridge_and_naas.py`) + updated pack count checks (`tests/test_innovation_and_twin.py`, `tests/test_control_tower_e2e.py`).**
