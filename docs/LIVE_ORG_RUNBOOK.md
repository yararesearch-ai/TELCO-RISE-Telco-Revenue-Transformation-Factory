# TELCO RISE End-to-End Execution & Live Salesforce Org Runbook

Single-file reference covering **every step** to run TELCO RISE locally, both **without live Salesforce orgs** (using the built-in EuroConnect Telecom synthetic estate) and **with real Salesforce CPQ and Revenue Cloud (RLM) sandboxes**.

---

## 0. Local Setup & Environment Check (Run First)
1. Install Python dependencies with `uv` and build the SvelteKit Control Tower UI (no Docker required):
   ```bash
   uv sync --locked
   npm --prefix apps/web install
   npm --prefix apps/web run build
   ```
2. Verify all automated tests and code checks pass:
   ```bash
   uv run --no-sync ruff check .
   uv run --no-sync pytest -v
   ```
3. Optional environment variables (keep secrets out of git; use `.env` locally):
   - `RISE_REGISTRY_DB`: SQLite DB path for the Control Tower (`apps` and `cli`).
   - `RISE_DATABASE_URL`: PostgreSQL + `pgvector` SQLAlchemy URL (overrides SQLite when set).
   - `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY`: Optional LLM keys for `rise agents --provider ...` (defaults to deterministic `offline` mode; PII/tokens are scrubbed before any external call).

---

## Path A: Running Offline Without Salesforce Orgs (EuroConnect Synthetic Estate)

Use this path when you do not have live Salesforce CPQ or Revenue Cloud credentials yet. Everything executes deterministically against `synthetic-data/euroconnect/`.

### A1. Discover, Map & Sync into Registry
```bash
uv run rise discover synthetic-data/euroconnect --family "Enterprise Connectivity" --html .agent-runtime/euroconnect-graph.html --report .agent-runtime/euroconnect-discovery.md
uv run rise map synthetic-data/euroconnect --family "Enterprise Connectivity"
uv run rise sync synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db
uv run rise status --state awaiting_approval --db .agent-runtime/demo.db
```

### A2. Run 11-Agent Workforce & Approve Human-Guided Rules
```bash
uv run rise agents synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db
uv run rise approve qcp:a0QEC0000001001 --by "lead-architect" --db .agent-runtime/demo.db
```

### A3. Generate Architecture, Metadata XML, SFDMU Bundle & Dry-Run Deploy
```bash
uv run rise architect synthetic-data/euroconnect --family "Enterprise Connectivity" --report .agent-runtime/euroconnect-arch.md
uv run rise package synthetic-data/euroconnect --family "Enterprise Connectivity" --output-dir .agent-runtime/euroconnect-bundle --db .agent-runtime/demo.db --with-metadata
uv run rise deploy .agent-runtime/euroconnect-bundle
```
Look inside `.agent-runtime/euroconnect-bundle/` for `sfdx-project.json`, `force-app/` (`ExpressionSetDefinition` XML, `DecisionMatrixDefinition` XML, `ContextDefinition` JSON), `integrations/` (`tmf-bridge-openapi.json`, `tmf-bridge.raml`, MuleSoft XML + DataWeave + contract tests), `reporting/reporting-migration-plan.json`, and ordered SFDMU CSVs.

### A4. Run Assurance, 33-Scenario Library, DRO, Reconciliation, Twin & Workshop Pack
```bash
uv run rise assure synthetic-data/euroconnect --db .agent-runtime/demo.db
uv run rise assure synthetic-data/euroconnect --library --db .agent-runtime/demo.db
uv run rise orchestrate synthetic-data/euroconnect --pattern hybrid_bridge
uv run rise reconcile synthetic-data/euroconnect
uv run rise twin synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db --report .agent-runtime/euroconnect-twin.md
uv run rise workshop synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db --report .agent-runtime/euroconnect-workshop.md
```

### A5. Launch the Interactive Control Tower Web UI
```bash
RISE_REGISTRY_DB=.agent-runtime/demo.db uv run rise-api
```
Open `http://127.0.0.1:8000/` in your browser to explore all 10 Control Tower views (`1. Business Value & ROI` through `10. Agent Workforce`).

---

## Path B: Testing With Real Salesforce CPQ + Revenue Cloud Sandboxes

Run all `sf` and live `uv run rise` commands from your normal terminal (outside any restricted sandbox so `sf` can read OS keychain tokens). **Only target sandbox or scratch orgs - never production.**

### B1. Install Salesforce Tooling & Authenticate Both Orgs
1. Verify `sf` CLI and install the SFDMU plugin + pin upstream Foundations:
   ```bash
   sf --version
   sf plugins install sfdmu
   git ls-remote https://github.com/SalesforceLabs/revenue-cloud-foundations.git HEAD
   ```
   *(Current pinned SHA is stored in `upstream/foundations-pin.json`.)*
2. Log in to source (CPQ) and target (Revenue Cloud) sandboxes:
   ```bash
   sf org login web --alias cpq-source-sbx
   sf org login web --alias rlm-target-sbx
   sf org display --target-org cpq-source-sbx
   sf org display --target-org rlm-target-sbx
   ```
3. Confirm `rlm-target-sbx` has required Revenue Cloud features enabled (`RevenueLifecycleManagement`, `ProductCatalogManagement`, `SalesforcePricing`, `ContextService`, `DynamicRevenueOrchestrator`), e.g. provisioned from `SalesforceLabs/revenue-cloud-foundations`.

### B2. Read-Only CPQ Discovery & Redaction (Safe Zero-Write Scan)
Extracts CPQ objects (`Product2`, features, options, rules, conditions, actions, discount tiers, lookup queries, QCP scripts), Apex, Flows, LWC, Visualforce, Billing rules, Reports, Dashboards, and Permission Sets, scrubs PII/tokens, and writes a local snapshot:
```bash
uv run rise discover \
  --org cpq-source-sbx \
  --export-snapshot .agent-runtime/live-cpq-snapshot \
  --html .agent-runtime/live-cpq-graph.html \
  --report .agent-runtime/live-cpq-assessment.md
```
Inspect `.agent-runtime/live-cpq-assessment.md` and `.agent-runtime/live-cpq-graph.html` to verify:
- Inactive legacy SKUs are flagged `retire_or_consolidate`.
- QCP JavaScript scripts (`SBQQ__CustomScript__c`) and callout Apex hooks are flagged `redesign_for_rc`.

### B3. Map, Sync, Approve & Review in Control Tower UI
```bash
uv run rise map .agent-runtime/live-cpq-snapshot --family "Enterprise Connectivity"
uv run rise sync .agent-runtime/live-cpq-snapshot --family "Enterprise Connectivity" --db .agent-runtime/live.db
uv run rise agents .agent-runtime/live-cpq-snapshot --family "Enterprise Connectivity" --db .agent-runtime/live.db
uv run rise status --state awaiting_approval --db .agent-runtime/live.db
```
Approve reviewed rules (`human_guided_proposal`):
```bash
uv run rise approve <entity_or_source_id> --by "<architect-name>" --db .agent-runtime/live.db
```
Or start the UI against your live snapshot DB and click **Approve** in `3. Control Plane & Approvals`:
```bash
RISE_REGISTRY_DB=.agent-runtime/live.db uv run rise-api
```

### B4. Package Deployable Metadata, Dry-Run & Execute Sandbox Load
```bash
uv run rise architect .agent-runtime/live-cpq-snapshot --report .agent-runtime/live-arch.md
uv run rise package .agent-runtime/live-cpq-snapshot \
  --output-dir .agent-runtime/live-bundle \
  --db .agent-runtime/live.db \
  --with-metadata

# 1. Dry-run Salesforce Metadata XML deployment (Pricing Procedures / Decision Matrices)
sf project deploy start \
  --source-dir .agent-runtime/live-bundle \
  --target-org rlm-target-sbx \
  --dry-run

# 2. Dry-run SFDMU data bundle validation (reads files locally; zero writes)
uv run rise deploy .agent-runtime/live-bundle
```
Once both dry-runs succeed and `gated_approvals` is empty (deploy metadata first without `--dry-run`, then run SFDMU):
```bash
sf project deploy start --source-dir .agent-runtime/live-bundle --target-org rlm-target-sbx
uv run rise deploy .agent-runtime/live-bundle --org rlm-target-sbx --execute --db .agent-runtime/live.db
```

### B5. Live Dual-Org Equivalence Sign-Off
Compare pricing between `cpq-source-sbx` and `rlm-target-sbx` on canonical scenarios:
```bash
uv run rise assure .agent-runtime/live-cpq-snapshot \
  --source-org cpq-source-sbx \
  --target-org rlm-target-sbx \
  --scenarios path/to/canonical_quotes.json \
  --db .agent-runtime/live.db \
  --output .agent-runtime/live-assurance.json
```
Before running live dual-org equivalence, verify these two integration endpoints (see `src/telco_rise/equivalence/live_runner.py`):
1. **Source CPQ (`cpq-source-sbx`):** Expects an Apex REST endpoint at `/services/apexrest/rise/v1/cpq-quote-eval` wrapping `SBQQ.ServiceRouter` to return `{totalMrc, totalNrc, totalTcv, effectiveDiscountPct, lines}`.
2. **Target RLM (`rlm-target-sbx`):** Calls `/services/data/v62.0/connect/rev/sales-transaction/actions/place`; verify field mapping in `_parse_snapshot` against your sandbox's Salesforce release response.

### B6. Generate Final Twin & Executive Workshop Evidence
```bash
uv run rise assure .agent-runtime/live-cpq-snapshot --library --db .agent-runtime/live.db
uv run rise orchestrate .agent-runtime/live-cpq-snapshot --pattern hybrid_bridge
uv run rise twin .agent-runtime/live-cpq-snapshot --db .agent-runtime/live.db --report .agent-runtime/live-twin.md
uv run rise workshop .agent-runtime/live-cpq-snapshot --db .agent-runtime/live.db --report .agent-runtime/live-workshop.md
```

---

## Git & Security Checklist Before Committing
```bash
git status   # Confirm .env, .venv/, .sf/, .sfdx/, and .agent-runtime/ are NOT tracked
uv run --no-sync ruff check .
uv run --no-sync pytest -v
```
