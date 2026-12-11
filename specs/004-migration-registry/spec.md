# Spec 004: Migration Registry & Approval State

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-008`

## Goal
Persist entity migration lifecycles (`Discovered -> Analysed -> Mapped -> AwaitingApproval -> Approved -> Migrated -> Reconciled -> SignedOff`) in a local SQLite (Postgres-ready) registry, replacing ephemeral CLI approval flags with auditable sign-off records (`rise registry sync`, `rise status`, `rise approve`).

## Non-Goals
- Multi-user RBAC / OAuth login (actor string recorded for audit trail in P0).
- Live Salesforce deployment execution (`Migrated` transitions remain explicitly invoked).
