# Salesforce Release & Capabilities Compatibility Matrix

TELCO RISE verifies target Salesforce API and Revenue Cloud capabilities against `upstream/foundations-pin.json` (`SalesforceLabs/revenue-cloud-foundations` commit `829375ae319764c4ad6bb304455a33815463dca3`).

| Capability | Minimum API Version | Required Salesforce Feature / License | Notes & Fallbacks |
|---|---|---|---|
| **Read-Only CPQ Discovery** | v58.0+ | Salesforce CPQ (`SBQQ`) | Graceful `optional=True` fallback for sub-objects (`PriceCondition`, `ErrorCondition`, `DiscountTier`). |
| **Product Catalog Management (PCM)** | v60.0+ | `ProductCatalogManagement` (`RevenueLifecycleManagement`) | Uses `ProductComponentGroup`, `ProductRelatedComponent`, `ProductSellingModel`, `AttributeDefinition`. |
| **Pricing Procedures & Matrices** | v61.0+ | `SalesforcePricing` + `ContextService` | Emits `ExpressionSetDefinition`, `DecisionMatrixDefinition`, and `ContextDefinition` (API v62.0 target). |
| **Sales Transaction Quoting API** | v62.0+ | `RevenueLifecycleManagement` | `/services/data/v62.0/connect/rev/sales-transaction/actions/place`; source CPQ uses Apex REST `SBQQ.ServiceRouter` wrapper. |
| **Dynamic Revenue Orchestrator (DRO)** | v62.0+ | `DynamicRevenueOrchestrator` | Commercial decomposition only; technical CFS/RFS provisioning delegates to operator OSS via `TMF641` / `TMF645`. |
| **Unified Asset Lifecycle (`AssetStatePeriod`)** | v61.0+ | Revenue Cloud Asset Management | Consolidates active `SBQQ__Subscription__c` records for MACD; expired history goes to archive cohort. |
| **SFI / Comms Cloud Extraction** | v60.0+ | Industries CME (`vlocity_cmt`) + OmniStudio | Extracts `ObjectClass`, `ProductChildItem`, `CalculationMatrix`, `DecompositionRelationship`, `OmniProcess`. |
