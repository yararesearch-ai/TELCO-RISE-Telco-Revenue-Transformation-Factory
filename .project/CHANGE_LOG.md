# Change Log

## 2026-12-11 — P0 Discovery Baseline & Vibe-Coding Harness
- Decoupled blueprint from TMAX; standardized on open Agent Skills, `rise` CLI, and thin `rise-mcp` (`docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md`).
- Defined 3 core schemas (`EstateGraph`, `TelcoOfferIR`, `QuoteScenario`/`EquivalenceReport`) in `docs/ARCHITECTURE.md` and `src/telco_rise/schemas/`.
- Initialized Python `uv` environment (`pyproject.toml`, `uv.lock`, `.gitignore`, `.env.example`).
- Added EuroConnect synthetic CPQ dataset (`synthetic-data/euroconnect/`) and `upstream/foundations-pin.json`.
- Implemented CPQ/QCP discovery scanner, `networkx` dependency graph, and `rise discover` CLI (`6/6` pytest passing, `ruff` clean).
- Added multi-agent vibe-coding harness (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `README.md`, `.project/`, `specs/`, `docs/decisions/`, `.agents/`, `.github/workflows/ci.yml`).
- Added §5.4 TM Forum ODA/Open API boundary (`TMF620/622/637/648/651/679` vs. `TMF635/638/639/641/645/678`), Core Revenue Cloud vs. Communications Cloud decision gate, and telco migration edge cases (serviceability pricing, 500+ line multi-site scale, `AssetStatePeriod` MACD, in-flight orders) to `docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md`.
- Implemented Spec 002 (`src/telco_rise/mapping/cpq_to_ir.py`, `src/telco_rise/equivalence/engine.py`, `rise map`, `rise assure`, and tests `tests/test_mapping.py`, `tests/test_equivalence.py`); 10/10 pytest passing.
- Implemented Spec 003 (`src/telco_rise/discovery/redactor.py`, `src/telco_rise/connectors/salesforce.py`, `src/telco_rise/discovery/html_report.py`, `rise discover --org --export-snapshot --html`, plus specs `003`–`006` roadmap); 16/16 pytest passing.
- Implemented Specs 004, 005, and 006: SQLite `MigrationRegistry` (`rise sync`, `rise status`, `rise approve`), `rise-mcp` domain server + `skills/` (`revenue-cloud`, `telecom`, `migration`, `assurance`), FastAPI Control Tower API (`rise-api`, `apps/api/main.py`, `Decimal` ROI calculator), and SvelteKit + Tailwind + `@xyflow/svelte` Control Tower UI (`apps/web/`).
