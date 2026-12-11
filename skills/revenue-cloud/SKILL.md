---
name: revenue-cloud
description: >-
  Salesforce Revenue Cloud (RLM) target architecture and PCM / Pricing Procedure patterns.
  Use when designing or validating Revenue Cloud Product Catalog Management, Product Selling
  Models, Attribute Definitions, Context Definitions, Pricing Procedures, or DRO targets.
---

# Revenue Cloud Target Architecture Skill

## Core Principles
1. **Not a CPQ lift-and-shift:** Map legacy `SBQQ__*` structures into Revenue Cloud primitives:
   - `Product2` + `SBQQ__ProductFeature__c` / `SBQQ__ProductOption__c` -> **PCM Commercial Products, Component Groups, and Product Relationships**
   - `SBQQ__SubscriptionPricing__c` / `ChargeType` -> **Product Selling Models** (`Term Monthly`, `Evergreen Monthly`, `One-Time`, `Usage`)
   - `SBQQ__LookupQuery__c` / Rate cards -> **Decision Matrices / Lookup Tables**
   - `SBQQ__PriceRule__c` / `SBQQ__DiscountSchedule__c` -> **Pricing Procedures & Expression Sets**
   - `SBQQ__CustomScript__c` (QCP) -> **Context Definitions + Pricing Procedures (Human-Guided)**
2. **Upstream Launchpad Reference:** Consult `upstream/foundations-pin.json` (`SalesforceLabs/revenue-cloud-foundations`, Apache-2.0) for verified PCM `datasets/qb-pcm`, `scripts/expression_sets/`, and `scripts/decision_tables/` patterns.
3. **Target Org Requirements:** Ensure target sandboxes/scratch orgs enable `RevenueLifecycleManagement`, `ProductCatalogManagement`, `SalesforcePricing`, `ContextService`, and `DynamicRevenueOrchestrator`.
