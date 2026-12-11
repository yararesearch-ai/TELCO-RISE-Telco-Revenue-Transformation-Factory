# Spec 001: P0 CPQ Estate Discovery, Dependency Graph & `rise discover` CLI

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-003`, `F-004`, `F-005`

## Goal
Provide a deterministic, read-only CPQ estate scanner that ingests an exported Salesforce CPQ snapshot (starting with `synthetic-data/euroconnect/`), constructs a directed dependency graph (`EstateGraph`), scores component complexity, assigns migration dispositions, and exposes results via `rise discover`.

## Non-Goals
- Live `sf` CLI org extraction (`F-009`).
- LLM-based intent summarisation (kept deterministic for P0 baseline).

## Verification Summary
- `uv run --no-sync pytest -v`: 6/6 tests passing (`tests/test_schemas.py`, `tests/test_discovery_cli.py`).
- `uv run --no-sync ruff check .`: 0 errors.
- `uv run --no-sync rise discover synthetic-data/euroconnect`: 31 nodes, 34 edges, 2 clusters.
