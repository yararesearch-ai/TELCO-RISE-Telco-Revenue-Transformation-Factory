# Design - Spec 010: Asset, Contract & Billing Reconciliation

## Modules
- `synthetic-data/euroconnect/contracts_and_assets.json`: 4 representative EuroConnect enterprise contracts (active clean, renewal-cohort, expired legacy ISDN, and billing-variance contract).
- `src/telco_rise/schemas/reconciliation.py`: `AssetDisposition`, `ReconciliationStatus`, `ContractReconciliationItem`, `ReconciliationReport`.
- `src/telco_rise/reconciliation/engine.py`: `reconcile_contracts_and_billing(source_dir, contracts_path=None, tolerance=Decimal("0.01"))`.
- `src/telco_rise/cli/app.py`: `rise reconcile`.
- `src/telco_rise/mcp_server.py`: `reconcile_contracts_and_billing_tool`.
- `src/telco_rise/api/app.py`: `GET /api/reconciliation`.
- `apps/web/`: Adds `8. Asset & Billing` view.
