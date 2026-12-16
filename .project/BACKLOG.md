# Product & Engineering Backlog

Legend: `[x]` Done | `[~]` In Progress / Planned Next | `[ ]` Backlog

## P0 - 90-Day Vertical Slice (Enterprise Connectivity)
- [x] **F-001:** Blueprint vendor decoupling & technical architecture (`docs/ARCHITECTURE.md`)
- [x] **F-002:** Python `uv` workspace, `.gitignore`, `pyproject.toml`, test & lint harness
- [x] **F-003:** Core Pydantic schemas (`EstateGraph`, `TelcoOfferIR`, `QuoteScenario`/`EquivalenceReport`)
- [x] **F-004:** EuroConnect synthetic CPQ estate & canonical quote fixtures (`synthetic-data/euroconnect/`)
- [x] **F-005:** Read-only CPQ/QCP discovery scanner, `networkx` dependency graph & `rise discover` CLI
- [x] **F-006:** Deterministic CPQ -> `TelcoOfferIR` -> Revenue Cloud PCM/Pricing mapper (`rise map`)
- [x] **F-007:** Revenue Equivalence Engine & canonical scenario runner (`rise assure`)
- [x] **F-008:** Migration Registry persistence (`Discovered -> Approved -> Migrated -> Reconciled`) in PostgreSQL/SQLite
- [x] **F-009:** Live read-only Salesforce CLI (`sf`) / Tooling API connector (`connectors/salesforce/`) with PII redaction + `--html` graph export
- [x] **F-010:** Thin `rise-mcp` domain server (`src/telco_rise/mcp_server.py` + `mcp/`) exposing discovery, mapping, registry, and equivalence tools
- [x] **F-011:** Product-owned Agent Skills (`skills/revenue-cloud/`, `skills/telecom/`, `skills/migration/`, `skills/assurance/`)
- [x] **F-012:** Unified SvelteKit + Svelte Flow web console (`apps/web/`) + FastAPI backend (`apps/api/`)

## P1 - Post-MVP Scale & Coexistence
- [x] **F-101:** Automated Target Architecture & TM Forum Open API generator (`RISE Architect` - `Spec 007`)
- [x] **F-101b:** Sandbox PCM/SFDMU data plan & deploy bundle generator (`§6.10` - `Spec 008`)
- [x] **F-102:** Enterprise Order Decomposition / DRO mapping (`RISE Migrate` - `Spec 009`)
- [x] **F-103:** Hybrid Bridge coexistence checks & `AssetStatePeriod` MACD (`Spec 009`)
- [x] **F-104:** Asset, contract & billing reconciliation engine (`Spec 010`)

## P2 - Revenue Innovation & Multi-Path Expansion
- [x] **F-201:** Private 5G, SD-WAN/SASE & IoT monetisation migration packs (`migration-packs/` - `Spec 011`)
- [x] **F-202:** Digital Migration Twin (`Spec 012`) & product Agent Skills (`skills/`)
- [x] **F-203:** All 7 Telco Migration Paths (`Specs 018-023`), tenant security (`Spec 024`), zero-scroll `About` view (`Spec 025`), and Lean 3-Screen `/hallmark redesign` Control Tower (`Spec 026`)
