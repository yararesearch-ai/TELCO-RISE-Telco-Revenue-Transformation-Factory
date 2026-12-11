# Spec 010: Asset, Contract & Billing Reconciliation (`F-104`)

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-104` (§6.5 Asset/Subscription Migration, §6.6 Billing Reconciliation, §16 Guardrail #2)

## Goal
1. Classify legacy CPQ Contracts, `SBQQ__Subscription__c` records, and Assets into `migrate_active_asset`, `migrate_on_renewal` (Pattern 5), `archive_only` (expired/legacy history), or `reconciliation_hold` - preventing indiscriminate historical migration.
2. Reconcile CPQ contracted MRC against external/billing schedule MRC using `Decimal` precision, surfacing exact currency variances before Revenue Cloud cutover.
3. Expose via `rise reconcile`, `rise-mcp`, `GET /api/reconciliation`, and the SvelteKit Control Tower.

## Non-Goals
- Mutating ERP/SAP invoice tables or executing historical archive ETL jobs.
