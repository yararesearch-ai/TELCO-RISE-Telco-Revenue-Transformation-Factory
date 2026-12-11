# Spec 014: Deployable Revenue Cloud Metadata & OpenAPI Generator

- **Status:** Completed (Verified 2026-12-11)
- **Goal:** Generate deployable Salesforce Metadata API XML/JSON artifacts (`sfdx-project.json`, `ExpressionSetDefinition` Pricing Procedures, `DecisionMatrixDefinition` lookup matrices, `ContextDefinition` mappings) plus OpenAPI 3.1 integration contracts (`TMF645`/`TMF678`) via `rise package --with-metadata` and `src/telco_rise/metadata_gen/`.
