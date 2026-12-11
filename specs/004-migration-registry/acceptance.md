# Acceptance Criteria - Spec 004

- [x] `MigrationRegistry` creates SQLite tables cleanly and persists records across instances.
- [x] `sync_from_graph` and `sync_from_mapping` mark `EuroConnectQCP` (`qcp:a0QEC0000001001`) as `awaiting_approval` without overwriting previously `approved` items on re-sync.
- [x] `approve` transitions `awaiting_approval -> approved`, sets `approved_by`, and appends an audit log entry.
- [x] `rise assure --db <db_path>` automatically uses persisted `approved_proposal_ids()` so `EC-SCEN-001` moves from `review_required` to `matched` after `rise approve`.
- [x] `rise sync`, `rise status`, and `rise approve` work cleanly and pass `pytest` + `ruff`.
