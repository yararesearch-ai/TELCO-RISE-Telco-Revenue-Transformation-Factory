# CLAUDE.md

Read and follow `AGENTS.md` as the canonical project instruction file.

Before starting work in a new session:
1. Read `.project/SESSION_HANDOFF.md` and `.project/CURRENT_STATE.md`.
2. Check `.project/ACTIVE_FEATURE.md` and the corresponding folder under `docs/local/specs/`.
3. Review relevant `docs/decisions/ADR-*.md` before changing architecture or dependencies.

At session end, update `.project/SESSION_HANDOFF.md` and `.project/CURRENT_STATE.md` and ensure `uv run --no-sync pytest -v` and `uv run --no-sync ruff check .` pass.
