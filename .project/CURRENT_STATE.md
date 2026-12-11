# Current Project State

**Last Updated:** 2026-12-11
**Current Phase:** Full Multi-Path Telco Transformation Factory (`Specs 001`-`024`) Complete

## What Is Built & Verified
- **Deep CPQ Extraction & Static AST Analysis (`Spec 013`):**
  - `src/telco_rise/discovery/code_analyzer.py` (QCP JS hooks, `SBQQ__*` field reads/mutations, Apex `HttpRequest`/callout & SOQL-in-loop detection) + `SalesforceCLIConnector` querying `PriceCondition`, `PriceAction`, `ErrorCondition`, `DiscountTier`, `Report`, `Dashboard`, and `PermissionSet`.
- **Deployable Revenue Cloud Metadata & OpenAPI (`Spec 014`):**
  - `src/telco_rise/metadata_gen/generator.py` (`rise package --with-metadata`) emitting `sfdx-project.json`, `ExpressionSetDefinition` XML, `DecisionMatrixDefinition` XML, `ContextDefinition` JSON, and `TMF645`/`TMF678` OpenAPI 3.1 contracts.
- **LangGraph AI Agent Workforce & SQLAlchemy Registry (`Spec 015`):**
  - `src/telco_rise/agents/` (`workforce.py` LangGraph `StateGraph`, `knowledge.py` `KnowledgeIndex` over `skills/`/`docs/`, `llm.py` PII-redacted adapter for OpenAI/Anthropic/Gemini + deterministic offline fallback) exposed via `rise agents`, `run_agent_workforce_tool`, and `POST /api/agents/run`.
  - `src/telco_rise/registry/store.py` upgraded to SQLAlchemy 2.x supporting SQLite (default) and PostgreSQL (`RISE_DATABASE_URL`).
- **Live Dual-Org Equivalence & Playwright Browser E2E (`Spec 016`):**
  - `src/telco_rise/equivalence/live_runner.py` (`rise assure --source-org ... --target-org ...`) targeting CPQ Apex REST & Revenue Cloud Sales Transaction API (`/connect/rev/sales-transaction/actions/place`).
  - `apps/web/` 10-view SvelteKit Control Tower verified end-to-end in headless Chromium (`tests/test_playwright_ui.py`).
