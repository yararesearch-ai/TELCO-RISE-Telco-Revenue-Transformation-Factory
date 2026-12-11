# Acceptance Criteria — Spec 003

- [x] `redact_text` and `redact_records` strip emails, phone numbers, and bearer/session tokens deterministically.
- [x] `SalesforceCLIConnector` builds an `EstateSnapshot` from `sf data query --json` responses and gracefully handles missing optional objects and missing `sf` binary.
- [x] `rise discover --org <alias>` executes live-path discovery cleanly and `--export-snapshot` writes standard snapshot JSON files.
- [x] `render_html_graph(graph)` produces a standalone HTML document with zero external `<script src>` / `<link>` dependencies and safely escaped node/edge JSON.
- [x] `rise discover synthetic-data/euroconnect --html <path>` writes the interactive HTML graph and passes `pytest` and `ruff`.
