# AGENTS.md - Canonical Instructions for TELCO RISE

This file is the single source of truth for AI coding agents (Antigravity, Claude Code, Cursor, Codex, GitHub Copilot) working in this repository.

## 1. Project Identity & Reference Docs
- **Product:** TELCO RISE - AI-led Salesforce CPQ to Revenue Cloud transformation platform.
- **Strategic Blueprint (source of product structure & scope):** `docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md`
- **Technical Architecture & 3 Core Schemas:** `docs/ARCHITECTURE.md`
- **Architecture Decisions:** `docs/decisions/ADR-*.md`
- **Live Project Memory:** `.project/CURRENT_STATE.md`, `.project/SESSION_HANDOFF.md`, `.project/BACKLOG.md`

## 2. Repository Split (Product vs. Vibe-Coding Harness)
- **Product folders** follow §18 of the Blueprint (`src/telco_rise/`, `synthetic-data/`, `tests/`, `upstream/`, and planned `apps/web/`, `cli/`, `mcp/`, `services/`, `agents/`, `skills/`, `ontology/`, `connectors/`, `migration-packs/`, `assurance/`).
- **Vibe-coding harness folders** support multi-agent continuity (`.project/`, `specs/`, `.agents/`, `docs/decisions/`). Keep `.agents/` (dev workflow) strictly separate from product `skills/` (TELCO RISE domain skills).

## 3. Tech Stack & Commands
- **Backend / Core:** Python 3.12+ managed with `uv` (`pyproject.toml`, `src/telco_rise/`).
- **Frontend (planned):** SvelteKit + Tailwind + Svelte Flow (`@xyflow/svelte`).
- **Verify everything before finishing a task:**
  ```bash
  uv run --no-sync pytest -v
  uv run --no-sync ruff check .
  uv run --no-sync rise discover synthetic-data/euroconnect
  ```

## 4. Non-Negotiable Engineering Rules
1. **No TMAX or proprietary vendor lock-in:** Use open Agent Skills, `rise` CLI, and thin `rise-mcp` over core Python services (`ADR-001`).
2. **Financial precision:** Always use `decimal.Decimal` (never `float`) for prices, discounts, MRC, NRC, TCV, and equivalence deltas (`ADR-004`).
3. **Deterministic first:** Separate deterministic metadata/AST parsing (`auto_deterministic`) from LLM-assisted redesign proposals (`human_guided_proposal`). Never rely on LLM confidence for financial sign-off.
4. **Data governance:** Never commit `.env`, `.sf/`, `.sfdx/`, credentials, or real customer metadata exports. Redact PII/commercial secrets before any external LLM call.
5. **Spec before implementation:** For new features, create or update `specs/<NNN>-<feature>/` before writing code, and do not silently reverse an accepted `ADR-*.md`.
6. **Keep project memory current:** At the end of any meaningful milestone, update `.project/CURRENT_STATE.md`, `.project/SESSION_HANDOFF.md`, `.project/BACKLOG.md`, and `.project/CHANGE_LOG.md`.
7. **No em dashes (`U+2014`):** Never use em dash characters anywhere in this project (code, UI copy, CLI output, tests, documentation, specs, or comments). Use standard ASCII punctuation instead (hyphens `-`, double hyphens `--`, colons `:`, commas, or parentheses).
