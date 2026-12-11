---
name: migration
description: >-
  End-to-end CPQ-to-Revenue-Cloud migration workflow using `rise` CLI and `rise-mcp`.
  Use when discovering an estate, building TelcoOfferIR mappings, managing Migration Registry
  states, or triaging human-guided QCP/Apex redesign proposals.
---

# TELCO RISE Migration Workflow Skill

## Standard Execution Sequence
1. **Discover (Read-Only + Redacted):**
   - Run `rise discover <snapshot_dir_or_--org>` (`--html` for interactive dependency graph).
   - Identify `retire_or_consolidate` dead SKUs and `redesign_for_rc` QCP/Apex hotspots.
2. **Map (`auto_deterministic` vs. `human_guided_proposal`):**
   - Run `rise map` to emit `TelcoOfferIR` and Revenue Cloud PCM proposals.
   - Never auto-translate QCP JS or Apex plugins without human review (`ADR-004`).
3. **Track & Approve:**
   - Run `rise sync` to populate the Migration Registry, inspect `rise status --state awaiting_approval`, and record explicit architect sign-off with `rise approve <entity_id> --by <name>`.
4. **Prove Equivalence:**
   - Run `rise assure --db <registry_db>` to verify zero currency delta (`Decimal`-exact) before cutover.
