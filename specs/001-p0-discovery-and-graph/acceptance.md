# Acceptance Criteria - Spec 001

- [x] `EstateGraph` Pydantic v2 contract validates nodes, directed edges, clusters, and summary counts.
- [x] `synthetic-data/euroconnect/` includes Products, Features/Options, Product Rules, Price Rules + Lookup Queries, Discount Schedules, QCP JS script, Apex/Flows/Integrations, and Canonical Quotes.
- [x] Scanner detects SKU references inside QCP JS (`EC-DIA-BASE`, `EC-NRC-INSTALL`) and marks QCP as `redesign_for_rc`.
- [x] Inactive legacy SKU (`EC-LEGACY-ISDN`) and inactive/deprecated dependents are marked `retire_or_consolidate`.
- [x] `--family "Enterprise Connectivity"` excludes unrelated product families (`EC-SDWAN-BASE`).
- [x] `rise discover` writes JSON (`--output`) and Markdown (`--report`) outputs cleanly and exits non-zero on missing paths.
