# Coding & Testing Rules

- Use Python 3.12+ with `uv` (`uv run --no-sync pytest -v`, `uv run --no-sync ruff check .`).
- Use `pydantic` v2 models in `src/telco_rise/schemas/` for all cross-module contracts.
- Always use `decimal.Decimal` (never `float`) for currency, rates, discounts, quantities, and equivalence deltas.
- Keep functions small, single-purpose, and cleanly typed; extract shared helpers instead of duplicating logic.
- Never delete existing functionality or relax test assertions to make checks pass.
- Every new module or CLI command requires unit/integration tests under `tests/`.
- Never use em dashes (`U+2014`) anywhere in code, UI strings, CLI output, tests, comments, specs, or documentation; use standard ASCII hyphens `-`, `--`, colons `:`, or commas instead.
