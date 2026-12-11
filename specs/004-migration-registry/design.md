# Design - Spec 004: Migration Registry

## Schema (`src/telco_rise/schemas/registry.py`)
- `MigrationState`: `discovered`, `analysed`, `mapped`, `awaiting_approval`, `approved`, `rework`, `migrated`, `reconciled`, `signed_off`.
- `RegistryRecord`: tracks `entity_id`, `source_id`, `entity_kind`, `name`, `estate_name`, `state`, `target_capability`, `requires_human_approval`, `approved_by`, `approved_at`, `notes`, `updated_at`.
- `RegistryAuditEntry`: immutable transition log (`entity_id`, `from_state`, `to_state`, `actor`, `comment`, `timestamp`).

## Store (`src/telco_rise/registry/store.py`)
- `MigrationRegistry(db_path)` backed by `sqlite3` (default `.agent-runtime/rise_registry.db`).
- `sync_from_graph(graph)` upserts all discovered nodes:
  - Preserves existing `approved` / `migrated` / `reconciled` / `signed_off` states across re-scans.
  - Marks `redesign_for_rc` items as `awaiting_approval` (`requires_human_approval=True`) and others as `analysed`.
- `sync_from_mapping(plan)` updates mapped offers and human-review items (`awaiting_approval`).
- `approve(entity_or_source_id, actor, comment)` resolves either `qcp:a0Q...` or raw `a0Q...`, records `approved_by`, and appends an audit row.
- `approved_proposal_ids()` returns approved `source_id`s so `rise assure --db ...` automatically applies architect-approved rules.
