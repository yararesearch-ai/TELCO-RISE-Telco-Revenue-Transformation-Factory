# Spec 005: Thin `rise-mcp` Domain Server & Product Agent Skills

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-010`, `F-011`

## Goal
1. Expose `discover`, `map`, `assure`, and `registry` operations via a thin Python `MCPServer` (`rise-mcp`, `mcp >= 1.26`) sharing `telco_rise` core services (`ADR-001`).
2. Author TELCO RISE domain Agent Skills (`skills/revenue-cloud/`, `skills/telecom/`, `skills/migration/`, `skills/assurance/`) compatible with Antigravity, Cursor, Claude Code, and Codex.

## Non-Goals
- Reimplementing generic Git/Salesforce CLI operations inside `rise-mcp` (use standard Git/Salesforce MCPs alongside `rise-mcp`).
