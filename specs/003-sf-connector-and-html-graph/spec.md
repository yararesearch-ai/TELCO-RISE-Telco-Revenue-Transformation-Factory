# Spec 003: Live Read-Only `sf` CLI Connector & Standalone HTML Dependency Graph

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-009` (read-only `sf` extraction + PII redaction), `--html` graph export

## Goal
1. Allow any Salesforce CPQ architect to run `rise discover --org <alias>` against a live CPQ sandbox/org using read-only `sf` CLI queries (`sf data query --json`), with automatic PII/credential redaction and optional snapshot export (`--export-snapshot`).
2. Add `--html <path>` to `rise discover` to emit a zero-dependency, self-contained interactive HTML dependency graph and complexity explorer (works offline on EuroConnect or live orgs).

## Non-Goals
- Mutating Salesforce org metadata or deploying Revenue Cloud records.
- Direct REST OAuth login flows (`sf org login` remains the user's authenticated CLI session).
