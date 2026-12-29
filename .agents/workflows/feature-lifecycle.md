# Workflow: Feature Lifecycle

Follow this sequence for any new feature or significant refactor:

1. **Orient:** Read `AGENTS.md`, `.project/CURRENT_STATE.md`, `.project/SESSION_HANDOFF.md`, and `.project/BACKLOG.md`.
2. **Spec first:** Create or update `docs/local/specs/<NNN>-<feature>/` (`spec.md`, `design.md`, `tasks.md`, `acceptance.md`). If making a cross-cutting architectural choice, add an ADR in `docs/decisions/` using `.agents/templates/adr-template.md`.
3. **Implement:** Write focused changes inside `src/telco_rise/` keeping schemas in `src/telco_rise/schemas/`.
4. **Verify:** Add tests in `tests/` and run:
   - `uv run --no-sync pytest -v`
   - `uv run --no-sync ruff check .`
   - Relevant `uv run --no-sync rise ...` smoke checks.
5. **Handoff:** Update `.project/CURRENT_STATE.md`, `.project/SESSION_HANDOFF.md`, `.project/BACKLOG.md`, `.project/ACTIVE_FEATURE.md`, and `.project/CHANGE_LOG.md`.
