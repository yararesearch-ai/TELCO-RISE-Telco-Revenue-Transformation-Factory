# Spec 020: Custom / Spreadsheet CPQ & Rate Card Ingestion -> Core Revenue Cloud

**Status:** Completed (Verified 2026-12-11)  
**Milestone:** Path 4 of `docs/MULTI_PATH_MIGRATION_IMPLEMENTATION_PLAN.md`

## 1. Objective
Allow regional FiberCos, InfraCos, TowerCos, and custom CPQ estates using spreadsheet rate cards (`.csv`) to ingest tabular connectivity pricing deterministically into an `EstateSnapshot`, evaluate quotes with `Decimal` precision, and emit deployable Revenue Cloud `DecisionMatrixDefinition` XML + SFDMU PCM bundles.

## 2. Deliverables
1. **Sample Fixture (`synthetic-data/fiberco-rates/rate_card.csv`):** Zone, bandwidth, term, `MRC`, `NRC`, and `Carrier_Tail_Markup` columns.
2. **CSV Ingestion Pipeline (`src/telco_rise/mapping/custom_cpq_ingest.py`):**
   - `ingest_rate_card_csv` parsing CSV rows using `decimal.Decimal` cleanly, generating a standardized snapshot directory (`products.json`, `price_rules.json` with `lookup_queries` + `matrix_rows`, `canonical_quotes.json`, etc.).
3. **Dynamic Matrix Lookup Equivalence (`src/telco_rise/equivalence/engine.py`):**
   - Evaluate `lookup_queries[].matrix_rows` deterministically for ingested offers without hardcoded SKU branches.
4. **CLI & API (`rise ingest-rates`, `POST /api/ingest/rates`) & UI integration (`6. Migration Bundle`).**
5. **Automated Tests (`tests/test_custom_ingest_and_federation.py`).**
