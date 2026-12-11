# Live Salesforce Org Verification & Cutover Runbook

Use this checklist when moving from the offline `synthetic-data/euroconnect/` baseline to a live **Salesforce CPQ** source org and **Salesforce Revenue Cloud (RLM)** target org.

---

## 1. Prerequisites & Upstream Pin
1. Install Salesforce CLI (`sf`) and SFDMU plugin:
   ```bash
   npm install -g @salesforce/cli
   sf plugins install sfdmu
   ```
2. Lock the exact upstream `SalesforceLabs/revenue-cloud-foundations` commit SHA:
   ```bash
   git ls-remote https://github.com/SalesforceLabs/revenue-cloud-foundations.git HEAD
   ```
   Record the SHA in `upstream/foundations-pin.json`.
3. Authenticate source and target orgs (never commit `.sf/` or `.sfdx/`):
   ```bash
   sf org login web --alias cpq-source-sbx
   sf org login web --alias rlm-target-sbx
   ```
4. Verify the target org has required Revenue Cloud features enabled (`RevenueLifecycleManagement`, `ProductCatalogManagement`, `SalesforcePricing`, `ContextService`, `DynamicRevenueOrchestrator`).

---

## 2. Read-Only CPQ Discovery & Redaction
Run read-only SOQL/Tooling queries against the source CPQ org, exporting a PII-redacted snapshot and an interactive HTML dependency graph:

```bash
uv run rise discover \
  --org cpq-source-sbx \
  --export-snapshot .agent-runtime/live-cpq-snapshot \
  --html .agent-runtime/live-cpq-graph.html \
  --report .agent-runtime/live-cpq-assessment.md
```

Review `.agent-runtime/live-cpq-assessment.md` and confirm:
- Inactive legacy SKUs are tagged `retire_or_consolidate`.
- QCP JavaScript scripts (`SBQQ__CustomScript__c`) and custom Apex hooks are tagged `redesign_for_rc`.

---

## 3. Map, Sync & Approve in Migration Registry
```bash
uv run rise map .agent-runtime/live-cpq-snapshot --family "Enterprise Connectivity"
uv run rise sync .agent-runtime/live-cpq-snapshot --family "Enterprise Connectivity" --db .agent-runtime/live.db
uv run rise status --state awaiting_approval --db .agent-runtime/live.db
```

After architect review of any `human_guided_proposal` rules:
```bash
uv run rise approve <entity_or_source_id> --by "<architect-name>" --db .agent-runtime/live.db
```

---

## 4. Architecture, SFDMU Packaging & Dry-Run Validation
```bash
uv run rise architect .agent-runtime/live-cpq-snapshot --report .agent-runtime/live-arch.md
uv run rise package .agent-runtime/live-cpq-snapshot --output-dir .agent-runtime/live-bundle --db .agent-runtime/live.db
uv run rise deploy .agent-runtime/live-bundle
```

Once `dry_run_validated` passes and `gated_approvals` is empty, execute against the target sandbox (after taking an SFDMU backup extract):
```bash
uv run rise deploy .agent-runtime/live-bundle --org rlm-target-sbx --execute --db .agent-runtime/live.db
```

---

## 5. Assurance & Digital Migration Twin Sign-Off
```bash
uv run rise assure .agent-runtime/live-cpq-snapshot --db .agent-runtime/live.db --output .agent-runtime/live-assurance.json
uv run rise orchestrate .agent-runtime/live-cpq-snapshot
uv run rise twin .agent-runtime/live-cpq-snapshot --db .agent-runtime/live.db --report .agent-runtime/live-twin.md
```

---

## 6. Initialize Git Repository (When Ready)
```bash
git init
git add .
git status   # Confirm .env, .venv, .sf, .agent-runtime/ are excluded
git commit -m "chore: initial TELCO RISE platform baseline (Specs 001-012)"
```
