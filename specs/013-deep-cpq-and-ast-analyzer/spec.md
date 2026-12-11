# Spec 013: Deep CPQ Extractor & Static JS/Apex Code Analyzer

- **Status:** Completed (Verified 2026-12-11)
- **Goal:** Upgrade `SalesforceCLIConnector` to query relational CPQ child tables (`SBQQ__PriceCondition__c`, `SBQQ__PriceAction__c`, `SBQQ__ErrorCondition__c`, `SBQQ__DiscountTier__c`), Reports/Dashboards/PermissionSets (§3.1), and add a deterministic static analyzer (`code_analyzer.py`) extracting QCP JS hooks, `SBQQ__*` fields, and Apex `HttpRequest`/callout dependencies.
