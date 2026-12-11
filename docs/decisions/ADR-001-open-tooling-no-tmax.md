# ADR-001: Open, Vendor-Free Tooling Architecture (No TMAX Dependency)

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
Early blueprint drafts referenced Tech Mahindra's `TMAX Skills`, `TMAX MCP`, and `TMAX CLI` for agent skills, tool access, and CLI orchestration. Relying on an external proprietary delivery stack introduces IP entanglement and blocks portability across customer environments.

## Options Considered
1. Keep TMAX as a required dependency for Skills, MCP, and CLI.
2. Build an entirely new proprietary multi-agent framework from scratch.
3. Adopt open standards (`AGENTS.md`, portable `SKILL.md`, standard MCP + `sf` CLI) with a thin, repo-owned `rise` CLI and `rise-mcp` domain facade over core Python services.

## Decision
Adopt **Option 3**. Keep all core domain logic in `src/telco_rise/`, expose it via a thin `rise` CLI (`typer`) and `rise-mcp` facade, reuse `SalesforceLabs/revenue-cloud-foundations` upstream skills, and author TELCO RISE domain skills directly inside the repository.

## Consequences
- Zero external vendor lock-in; full IP ownership.
- Coding agents (Antigravity, Claude Code, Cursor, Codex, Copilot) are interchangeable.
- Small upfront responsibility to maintain `rise` CLI and `rise-mcp` wrappers over core Python services.
