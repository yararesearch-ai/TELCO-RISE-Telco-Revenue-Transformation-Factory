# TELCO RISE — Telco Revenue Transformation Factory

An AI-assisted, metadata-driven platform for transforming telecommunications **Salesforce CPQ** estates into **Salesforce Revenue Cloud** without risking active revenue.

- **Strategic Blueprint:** [docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md](docs/TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md)
- **Technical Architecture & Core Schemas:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Agent Instructions:** [AGENTS.md](AGENTS.md)
- **Live Project State & Backlog:** [.project/CURRENT_STATE.md](.project/CURRENT_STATE.md), [.project/BACKLOG.md](.project/BACKLOG.md)

## Quickstart

Requires Python 3.12+ and `uv`.

```bash
# Install dependencies into .venv
uv sync

# Run CPQ estate discovery against the EuroConnect synthetic dataset
uv run rise discover synthetic-data/euroconnect

# Filter to Enterprise Connectivity and export JSON + Markdown report
uv run rise discover synthetic-data/euroconnect \
  --family "Enterprise Connectivity" \
  --output .agent-runtime/euroconnect-graph.json \
  --report .agent-runtime/euroconnect-report.md

# Run tests and lint
uv run pytest -v
uv run ruff check .
```

## Current Workspace Layout

```text
├── AGENTS.md / CLAUDE.md / GEMINI.md   # Cross-agent project instructions
├── .agents/                            # Dev harness rules, workflows & templates
├── .project/                           # Persistent state, handoff, backlog & issues
├── specs/                              # Feature-level specs & acceptance criteria
├── docs/
│   ├── TELCO_RISE_Revenue_Cloud_Transformation_Blueprint.md
│   ├── ARCHITECTURE.md
│   └── decisions/                      # Architecture Decision Records (ADRs)
├── src/telco_rise/                     # Shared Python core (schemas, discovery, cli)
├── synthetic-data/euroconnect/         # EuroConnect Telecom synthetic CPQ snapshot
├── upstream/foundations-pin.json       # Reference pin for SalesforceLabs/revenue-cloud-foundations
└── tests/                              # Automated unit & CLI tests
```
