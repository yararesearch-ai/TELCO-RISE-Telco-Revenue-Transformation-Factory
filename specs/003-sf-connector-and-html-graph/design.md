# Design — Spec 003: Live `sf` Connector & HTML Graph

## 1. Modules
- `src/telco_rise/discovery/redactor.py`: Deterministic PII & secret scrubber (emails, phone patterns, bearer tokens, Salesforce session/instance URLs) applied to metadata attributes before saving snapshots or passing downstream.
- `src/telco_rise/connectors/salesforce.py`: Read-only `sf` CLI wrapper (`subprocess.run(["sf", "data", "query", ...], check=False)`) extracting `Product2`, `SBQQ__ProductFeature__c`, `SBQQ__ProductOption__c`, `SBQQ__ProductRule__c`, `SBQQ__PriceRule__c`, `SBQQ__LookupQuery__c`, `SBQQ__DiscountSchedule__c`, `SBQQ__CustomScript__c`, `ApexClass`, `FlowDefinitionView`, and `NamedCredential` into an `EstateSnapshot` (gracefully handling missing/unlicensed SObjects).
- `src/telco_rise/discovery/html_report.py`: Self-contained HTML5/SVG/JS interactive dependency graph renderer (offline-safe, no external CDN, safe JSON/HTML escaping, disposition filters, search, and node detail drawer).
- `src/telco_rise/cli/app.py`: Extends `rise discover` with `--org`, `--export-snapshot`, and `--html`.
