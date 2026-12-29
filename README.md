# TELCO RISE - AI-Led Telecom Revenue Transformation Factory

[![CI](https://img.shields.io/github/actions/workflow/status/yararesearch-ai/TELCO-RISE-Telco-Revenue-Transformation-Factory/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/yararesearch-ai/TELCO-RISE-Telco-Revenue-Transformation-Factory/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-2563EB?style=flat-square)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Control Tower: SvelteKit + FastAPI](https://img.shields.io/badge/Control%20Tower-SvelteKit%20%2B%20FastAPI-FF3E00?style=flat-square&logo=svelte&logoColor=white)](apps/web)
[![CLI: 20 Commands](https://img.shields.io/badge/CLI-20%20rise%20commands-0EA5E9?style=flat-square)](src/telco_rise/cli/app.py)
[![MCP: 15 Domain Tools](https://img.shields.io/badge/MCP-15%20Domain%20Tools-6D28D9?style=flat-square)](mcp/README.md)
[![TM Forum Open APIs](https://img.shields.io/badge/TM%20Forum-TMF620--TMF679-10B981?style=flat-square)](docs/ARCHITECTURE.md)
[![Financial Precision: Decimal](https://img.shields.io/badge/Precision-decimal.Decimal-059669?style=flat-square)](docs/decisions/ADR-004-decimal-financial-precision.md)

**TELCO RISE** is an open, vendor-neutral engineering platform that transforms legacy telecom **Salesforce CPQ (`SBQQ`)**, **Vlocity / SFI Communications Cloud**, **spreadsheet rate cards**, and **monolithic BSS catalogs** into **Salesforce Core Revenue Cloud (RLM + DRO)** with deterministic static analysis, `decimal.Decimal` pricing parity verification, TM Forum Open API contracts, and human-in-the-loop governance.

Built with **zero proprietary middleware lock-in** (`CLI + MCP + Agent Skills + Control Tower UI`), it lets telecom architects, Revenue Cloud engineers, and CFO/CTO cutover boards inspect, validate, package, and assure transformations before touching production revenue.

---

## Why Legacy Telco Migrations Stall (And What TELCO RISE Solves)

Telecom transformations rarely stall because teams lack slide decks. They stall when hidden pricing code, multi-site bundles, and billing parity risk make moving off legacy catalogs too risky to sign off.

| Enterprise Telco Problem | How TELCO RISE Solves It |
|---|---|
| **Opaque Custom Logic (QCP JS, Apex, OmniStudio)** | Static AST parsers inspect `onInit`/`onAfterCalculate` QCP hooks, `SBQQ__*` field mutations, Apex SOQL/callouts, LWC/Visualforce, DataRaptors, and OmniScripts *before* any LLM generates redesign proposals. |
| **Silent Revenue Drift (MRC / NRC / TCV Mismatches)** | Every quote simulation, tier calculation, overage tier, and variance delta is computed with `decimal.Decimal` (never `float`) across canonical and 33-scenario telecom benchmark suites. |
| **LLM Hallucination & Data Exposure Risk** | Strict two-phase split: deterministic discovery & IR mapping come first; PII, tokens, and commercial secrets are scrubbed (`redact_text`) prior to optional OpenAI/Anthropic/Gemini calls (offline deterministic fallback built in). |
| **Fragmented Multi-Path Estates (CPQ, SFI, Excel, M&A)** | Instead of 7 disconnected scripts, every source estate compiles into one canonical **EstateGraph** and **TelcoOfferIR** hub, feeding unified RLM XML, SFDMU CSVs, and DRO decomposition emitters. |
| **Hybrid BSS Coexistence & MACD Risk** | Generates full `TMF620-TMF679` OpenAPI 3.1, RAML 1.0, and MuleSoft bridge artifacts plus `AssetStatePeriod` MACD and split-horizon ownership checks so active Amdocs/Netcracker/SAP billing keeps running safely during phased cutover. |
| **Proprietary Accelerator Lock-In** | Open **Apache-2.0** Python core wrapped by 20 `rise` CLI commands, a 15-tool `rise-mcp` server, 5 domain Agent Skills, and a Lean 3-Screen Control Tower UI. |

---

## Hub-and-Spoke Architecture

```mermaid
flowchart LR
    subgraph Sources["1. Read-Only Source Intake (7 Paths)"]
        S1["Salesforce CPQ + Billing"]
        S2["Vlocity SFI CME / OmniStudio"]
        S3["CSV Rate Cards & Custom CPQ"]
        S4["M&A Multi-Org & Legacy BSS"]
    end

    subgraph Core["2. Canonical Deterministic Hub"]
        EX["Read-Only Extractors + PII Redactor"]
        AST["NetworkX Graph & Static AST"]
        IR["TelcoOfferIR & Federation Engine"]
        EQ["Decimal Parity Gate (MRC/NRC/TCV)"]
        AG["11-Agent LangGraph Workforce"]
        REG["Tenant Registry (SQLite/PG) + Fernet Keys"]
        EX --> AST --> IR --> EQ
        IR -.-> AG --> REG --> EQ
    end

    subgraph Outputs["3. Target Revenue Cloud & Delivery"]
        RLM["RLM SFDX Metadata XML + SFDMU CSVs"]
        TMF["DRO + TMF620-TMF679 / RAML / MuleSoft"]
        UI["20 CLI cmds / 15 MCP tools / Control Tower UI"]
    end

    Sources --> EX
    EQ --> RLM
    IR --> TMF
    UI --> REG
```

---

## 7 Supported Telecom Migration Paths

All 7 telecom migration paths are built and test-verified:

| Path | Migration Scenario | Key Modules & Entrypoints |
|---|---|---|
| **1. Salesforce CPQ -> Core RLM** | `SBQQ` bundles, Discount Schedules, Price Rules, QCP JS, and Salesforce Billing -> PCM, Pricing Procedures, and DRO | `rise discover`, `rise map`, `rise package --with-metadata`, `rise assure` |
| **2. Vlocity SFI CME -> Core RLM** | `vlocity_cmt__*` catalogs, ObjectClass, AttributeAssignments, ContextRules, CalculationMatrices, and OM Decomposition -> Core RLM + DRO | `rise discover --source-type sfi`, `SfiExtractor`, `sfi_to_ir.py`, `sfi_om_to_dro.py` |
| **3. SFI Managed -> Core OmniStudio** | Keep Communications Cloud EPC while migrating off `vlocity_cmt` managed runtime to Industries Core + Standard OmniStudio | `rise modernize-sfi`, `GET /api/modernise/sfi-core`, `sfi-managed-to-core` pack |
| **4. Spreadsheets & Custom CPQ -> RLM** | Ingest Excel/CSV telecom rate cards (`Site_Zone`, `Bandwidth_Mbps`, `MRC`, `NRC`, `Carrier_Tail_Markup`) into Decision Matrices | `rise ingest-rates`, `POST /api/ingest/rates`, UI CSV upload |
| **5. Multi-Org / M&A Consolidation** | Deduplicate 4-10 country Salesforce orgs into Global TMF620 offer templates + regional rate/currency overlays | `rise consolidate`, `POST /api/consolidate`, `federated_consolidator.py` |
| **6. Legacy BSS -> Composable Bridge** | Replace CRM/order capture UIs with Revenue Cloud while keeping Amdocs/Netcracker/CSG/SAP OCS via `TMF620-TMF679` OpenAPI/RAML/MuleSoft | `rise architect --bridge-dir`, `bss_bridge_gen.py` |
| **7. NaaS / CAMARA & Agentic RevOps** | Dynamic pooled/burst usage rating, wholesale NNI revenue-share splits, and Agentforce Topic/Action blueprints backed by 8 Innovation Packs | `rise innovate`, `naas-camara`, `agentic-sales-ops` |

---

## Quickstart (5 Minutes, No Salesforce Org Required)

TELCO RISE ships with three ready-to-run synthetic telecom estates (`synthetic-data/euroconnect/`, `synthetic-data/sfi-enterprise/`, and `synthetic-data/fiberco-rates/`) so you can run the full transformation pipeline offline on day one.

### 1. Install Dependencies & Check Environment

Requires **Python 3.12+**, [`uv`](https://docs.astral.sh/uv/), and **Node.js 20+ / pnpm** (for the web UI).

```bash
uv sync --locked
uv run --no-sync rise doctor
```

### 2. Run the Core Transformation Pipeline Offline

```bash
# 1. Discover CPQ + QCP/Apex dependencies and export interactive HTML graph + report
uv run --no-sync rise discover synthetic-data/euroconnect \
  --family "Enterprise Connectivity" \
  --html .agent-runtime/euroconnect-graph.html \
  --report .agent-runtime/euroconnect-discovery.md

# 2. Map to TelcoOfferIR + Revenue Cloud PCM plan and sync tenant-scoped Registry
uv run --no-sync rise map synthetic-data/euroconnect --family "Enterprise Connectivity"
uv run --no-sync rise sync synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db
uv run --no-sync rise status --state awaiting_approval --db .agent-runtime/demo.db

# 3. Run the 11-Agent LangGraph Workforce and approve a gated QCP proposal
uv run --no-sync rise agents synthetic-data/euroconnect --family "Enterprise Connectivity" --db .agent-runtime/demo.db
uv run --no-sync rise approve qcp:a0QEC0000001001 --by "lead-architect" --db .agent-runtime/demo.db

# 4. Run Decimal equivalence verification (canonical quotes + 33-scenario library)
uv run --no-sync rise assure synthetic-data/euroconnect --db .agent-runtime/demo.db
uv run --no-sync rise assure synthetic-data/euroconnect --library --db .agent-runtime/demo.db

# 5. Generate deployable SFDX RLM metadata XML, TMF OpenAPI/RAML/MuleSoft contracts & SFDMU CSVs
uv run --no-sync rise architect synthetic-data/euroconnect --bridge-dir .agent-runtime/bss-bridge
uv run --no-sync rise package synthetic-data/euroconnect --output-dir .agent-runtime/bundle --db .agent-runtime/demo.db --with-metadata
uv run --no-sync rise deploy .agent-runtime/bundle   # Dry-run validation by default
```

### 3. Try Multi-Path CLI Commands (SFI, CSV Rate Cards, M&A Federation)

```bash
# Path 2 & 3: SFI / Vlocity CME discovery + Core OmniStudio readiness assessment
uv run --no-sync rise discover synthetic-data/sfi-enterprise --source-type sfi
uv run --no-sync rise modernize-sfi synthetic-data/sfi-enterprise

# Path 4: Spreadsheet CSV rate card -> TelcoOfferIR + DecisionMatrix
uv run --no-sync rise ingest-rates synthetic-data/fiberco-rates/rate_card.csv --sku FIBER-DIA --family "Fiber & Wholesale"

# Path 5: Multi-org M&A catalog deduplication (Global TMF620 + Local Overlays)
uv run --no-sync rise consolidate synthetic-data/euroconnect synthetic-data/sfi-enterprise
```

### 4. Launch the Control Tower Web UI

Build the SvelteKit frontend once, then serve the unified UI + FastAPI backend on a single port:

```bash
npm --prefix apps/web install
npm --prefix apps/web run build
RISE_REGISTRY_DB=.agent-runtime/demo.db uv run --no-sync rise-api
```

Open `http://127.0.0.1:8000/` in your browser to explore the **Lean 3-Screen Control Tower** (plus the bottom `About TELCO RISE` infographic view):
1. **1. Topology & Mapping:** Interactive Svelte Flow dependency graph + Component Inspector, TM Forum API & Data Ownership matrices, live SFI Core assessment, Multi-Org consolidation, and browser CSV rate-card upload/ingest.
2. **2. Cutover Gate:** Tenant-scoped (`X-Tenant-Id`) human approval registry, live Decimal MRC/NRC/TCV equivalence parity + 33-scenario library, Contract/Billing reconciliation, SFDMU bundle builder, DRO pattern coexistence & Agent execution traces, and Fernet-encrypted sandbox connections (`/api/connections`).
3. **3. Executive Case:** Editable ROI business case calculator, Digital Migration Twin readiness score (`%`), Customer Assessment Workshop Pack, and 8 Telco Innovation Packs (`private-5g`, `sdwan`, `iot`, `fiber-wholesale`, `partner-digital-commerce`, `naas-camara`, `agentic-sales-ops`, `sfi-managed-to-core`).

---

## 3 Open Delivery Interfaces

| Interface | What It Exposes | Best Used For |
|---|---|---|
| **CLI (`rise`)** | 20 commands: `info`, `discover`, `map`, `assure`, `sync`, `status`, `approve`, `architect`, `package`, `deploy`, `orchestrate`, `reconcile`, `innovate`, `twin`, `agents`, `workshop`, `ingest-rates`, `consolidate`, `modernize-sfi`, `doctor` | GitOps pipelines, CI equivalence gates, automated snapshot extraction, SFDMU dry-run/live runs |
| **MCP Server (`rise-mcp`) & Agent Skills (`skills/`)** | 15 `@mcp.tool()` tools + 5 open Agent Skill packs (`revenue-cloud`, `telecom`, `migration`, `assurance`, `tm-forum`) | AI coding agents (Antigravity, Claude Code, Cursor, Codex) querying estate graphs, mapping offers, approving proposals, and debugging parity deltas |
| **Control Tower UI (`apps/web/` + `rise-api`)** | Lean 3-Screen SvelteKit UI over FastAPI with Source Estate + `X-Tenant-Id` switching and live SQLite/PostgreSQL persistence | Visual dependency inspection, human cutover governance, encrypted sandbox setup, and CTO/CFO ROI & Twin readiness workshops |

See [mcp/README.md](mcp/README.md) to register `rise-mcp` with your AI IDE or CLI assistant.

---

## Live Salesforce Sandbox Execution

TELCO RISE pins verified Revenue Cloud scratch/sandbox prerequisites against `SalesforceLabs/revenue-cloud-foundations` in [upstream/foundations-pin.json](upstream/foundations-pin.json) and documents API versions (`v60.0` to `v62.0+`) and required licenses (`PCM`, `SalesforcePricing`, `ContextService`, `DRO`, `AssetStatePeriod`) in [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md).

When you are ready to run read-only discovery, SFDMU deployment, and live dual-org quote equivalence (`rise assure --source-org ... --target-org ...`) against real CPQ/Vlocity and Revenue Cloud sandboxes, follow the step-by-step instructions in [docs/LIVE_ORG_RUNBOOK.md](docs/LIVE_ORG_RUNBOOK.md).

> **Safety Policy:** Never run live tests against production orgs. Never commit `.env`, `.sf/`, `.sfdx/`, credentials, or real customer exports. Review [SECURITY.md](SECURITY.md) for Fernet credential encryption (`RISE_CREDENTIAL_KEY`), tenant isolation (`X-Tenant-Id`), and PII redaction details.

---

## Verification & Development

Run the full quality gate locally before opening a PR:

```bash
# Python lint + unit & integration tests (59 tests)
uv run --no-sync ruff check .
uv run --no-sync pytest --ignore=tests/test_playwright_ui.py -v

# SvelteKit typecheck & production build
npm --prefix apps/web run check
npm --prefix apps/web run build

# End-to-end Chromium Playwright test against live FastAPI + SvelteKit bundle
uv run --no-sync pytest tests/test_playwright_ui.py -v
```

---

## Repository Structure

```text
├── src/telco_rise/
│   ├── agents/                 # 11-agent LangGraph workforce, KnowledgeIndex, PII-redacted LLM adapter
│   ├── api/                    # FastAPI Control Tower API + static web mount (`rise-api`)
│   ├── architect/              # Target Architecture & full TMF620-TMF679 BSS Bridge generator
│   ├── cli/                    # 20-command Typer CLI (`rise`)
│   ├── connectors/             # Read-only sf CLI / SFI extractors & Fernet credential vault
│   ├── deployment/             # Ordered SFDMU PCM bundler & dry-run/live runner
│   ├── discovery/              # NetworkX graph scanner, static QCP/Apex/OmniStudio AST & PII redactor
│   ├── equivalence/            # Decimal MRC/NRC/TCV engine, 33-scenario library & live dual-org runner
│   ├── fulfillment/            # DRO decomposition, SFI OM->DRO & AssetStatePeriod MACD coexistence
│   ├── innovation/             # 8 Telco Innovation Packs & Digital Migration Twin
│   ├── mapping/                # CPQ/SFI -> TelcoOfferIR, CSV rate-card ingest & M&A multi-org federation
│   ├── metadata_gen/           # Deployable SFDX project, ExpressionSet/DecisionMatrix XML & OpenAPI/RAML
│   ├── modernisation/          # SFI Managed Package -> Industries Core + Standard OmniStudio assessor
│   ├── reconciliation/         # Contract/asset/billing disposition engine
│   ├── registry/               # Tenant-scoped SQLAlchemy store (SQLite / PostgreSQL)
│   ├── schemas/                # Canonical Pydantic models (EstateGraph, TelcoOfferIR, EquivalenceReport)
│   └── workshop/               # Executive Customer Assessment Workshop & MVP Scorecard generator
├── apps/web/                   # Lean 3-Screen SvelteKit 5 + Tailwind + @xyflow/svelte Control Tower
├── skills/                     # Open product Agent Skills (revenue-cloud, telecom, migration, assurance, tm-forum)
├── mcp/                        # Thin `rise-mcp` configuration & setup guide
├── migration-packs/            # 8 Telco domain packs (private-5g, sdwan, iot, fiber-wholesale, partner-digital-commerce, naas-camara, agentic-sales-ops, sfi-managed-to-core)
├── ontology/                   # Shared Telco + TM Forum domain ontology
├── synthetic-data/             # EuroConnect CPQ, SFI Enterprise CME, and FiberCo CSV rate-card fixtures
├── docs/                       # Architecture, ADRs, Runbook, Compatibility Matrix
└── tests/                      # 59 Python/API/CLI unit & integration tests + Playwright E2E
```

---

## Documentation Index

- **Technical Architecture & Schemas:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Live Sandbox Runbook:** [docs/LIVE_ORG_RUNBOOK.md](docs/LIVE_ORG_RUNBOOK.md)
- **Salesforce API & License Matrix:** [docs/COMPATIBILITY_MATRIX.md](docs/COMPATIBILITY_MATRIX.md)
- **Security & Multi-Tenancy:** [SECURITY.md](SECURITY.md)
- **Architecture Decision Records:** [docs/decisions/](docs/decisions/)

---

## License & Attribution

Licensed under the [Apache License 2.0](LICENSE) (see [NOTICE](NOTICE) for copyright attribution and third-party trademark disclosures).

TELCO RISE is an independent open-source project maintained by **yararesearch-ai** and is not affiliated with, endorsed by, or sponsored by Salesforce, Vlocity, or TM Forum.
