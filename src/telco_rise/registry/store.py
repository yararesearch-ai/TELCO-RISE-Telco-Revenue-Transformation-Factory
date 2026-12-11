"""SQLite-backed Migration Registry tracking entity lifecycles and approvals."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from telco_rise.mapping.cpq_to_ir import RevenueCloudMappingPlan
from telco_rise.schemas.estate_graph import Disposition, EstateGraph
from telco_rise.schemas.registry import (
    MigrationState,
    RegistryAuditEntry,
    RegistryRecord,
)

DEFAULT_REGISTRY_PATH = Path(".agent-runtime/rise_registry.db")

_PRESERVED_STATES: set[str] = {
    MigrationState.APPROVED.value,
    MigrationState.MIGRATED.value,
    MigrationState.RECONCILED.value,
    MigrationState.SIGNED_OFF.value,
}


class MigrationRegistry:
    """Persistent store for entity migration states and approval audit trails."""

    def __init__(self, db_path: Path = DEFAULT_REGISTRY_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS registry_entities (
                    entity_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    entity_kind TEXT NOT NULL,
                    name TEXT NOT NULL,
                    estate_name TEXT NOT NULL,
                    state TEXT NOT NULL,
                    target_capability TEXT NOT NULL,
                    requires_human_approval INTEGER NOT NULL DEFAULT 0,
                    approved_by TEXT,
                    approved_at TEXT,
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS registry_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_id TEXT NOT NULL,
                    from_state TEXT,
                    to_state TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    comment TEXT NOT NULL DEFAULT '',
                    timestamp TEXT NOT NULL
                )
                """
            )

    def _row_to_record(self, row: sqlite3.Row) -> RegistryRecord:
        return RegistryRecord(
            entity_id=row["entity_id"],
            source_id=row["source_id"],
            entity_kind=row["entity_kind"],
            name=row["name"],
            estate_name=row["estate_name"],
            state=MigrationState(row["state"]),
            target_capability=row["target_capability"],
            requires_human_approval=bool(row["requires_human_approval"]),
            approved_by=row["approved_by"],
            approved_at=(
                datetime.fromisoformat(row["approved_at"]) if row["approved_at"] else None
            ),
            notes=row["notes"],
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def _append_audit(
        self,
        conn: sqlite3.Connection,
        entity_id: str,
        from_state: str | None,
        to_state: str,
        actor: str,
        comment: str,
        timestamp: str,
    ) -> None:
        conn.execute(
            """
            INSERT INTO registry_audit_log
                (entity_id, from_state, to_state, actor, comment, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (entity_id, from_state, to_state, actor, comment, timestamp),
        )

    def sync_from_graph(
        self,
        graph: EstateGraph,
        actor: str = "rise-discover",
    ) -> list[RegistryRecord]:
        """Upsert discovered estate nodes into the registry, preserving approvals."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            for node in graph.nodes:
                needs_approval = node.disposition == Disposition.REDESIGN_FOR_RC
                target_state = (
                    MigrationState.AWAITING_APPROVAL.value
                    if needs_approval
                    else MigrationState.ANALYSED.value
                )
                existing = conn.execute(
                    "SELECT state FROM registry_entities WHERE entity_id = ?",
                    (node.id,),
                ).fetchone()

                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO registry_entities (
                            entity_id, source_id, entity_kind, name, estate_name,
                            state, target_capability, requires_human_approval,
                            notes, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            node.id,
                            node.source_id,
                            node.kind.value,
                            node.name,
                            graph.estate_name,
                            target_state,
                            node.target_rc_capability,
                            int(needs_approval),
                            node.rationale,
                            now,
                        ),
                    )
                    self._append_audit(
                        conn,
                        node.id,
                        None,
                        target_state,
                        actor,
                        "Synced from EstateGraph discovery",
                        now,
                    )
                else:
                    current_state = existing["state"]
                    next_state = (
                        current_state if current_state in _PRESERVED_STATES else target_state
                    )
                    conn.execute(
                        """
                        UPDATE registry_entities
                        SET name = ?, target_capability = ?, requires_human_approval = ?,
                            state = ?, notes = ?, updated_at = ?
                        WHERE entity_id = ?
                        """,
                        (
                            node.name,
                            node.target_rc_capability,
                            int(needs_approval),
                            next_state,
                            node.rationale,
                            now,
                            node.id,
                        ),
                    )
        return self.list_records()

    def sync_from_mapping(
        self,
        plan: RevenueCloudMappingPlan,
        actor: str = "rise-map",
    ) -> list[RegistryRecord]:
        """Mark mapped offers as `mapped` and human-guided rules as `awaiting_approval`."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            for offer in plan.offers:
                product_entity_id = f"product:{offer.sku}"
                row = conn.execute(
                    "SELECT state FROM registry_entities WHERE entity_id = ?",
                    (product_entity_id,),
                ).fetchone()
                if row and row["state"] not in _PRESERVED_STATES:
                    conn.execute(
                        "UPDATE registry_entities SET state = ?, updated_at = ? "
                        "WHERE entity_id = ?",
                        (MigrationState.MAPPED.value, now, product_entity_id),
                    )
                    self._append_audit(
                        conn,
                        product_entity_id,
                        row["state"],
                        MigrationState.MAPPED.value,
                        actor,
                        "Mapped to TelcoOfferIR and Revenue Cloud PCM",
                        now,
                    )

            for item in plan.human_review_items:
                row = conn.execute(
                    "SELECT entity_id, state FROM registry_entities WHERE source_id = ?",
                    (item.rule_id,),
                ).fetchone()
                if row and row["state"] not in _PRESERVED_STATES:
                    conn.execute(
                        """
                        UPDATE registry_entities
                        SET state = ?, requires_human_approval = 1, updated_at = ?
                        WHERE entity_id = ?
                        """,
                        (MigrationState.AWAITING_APPROVAL.value, now, row["entity_id"]),
                    )
        return self.list_records()

    def transition(
        self,
        entity_or_source_id: str,
        to_state: MigrationState,
        actor: str,
        comment: str = "",
    ) -> RegistryRecord:
        """Transition an entity (matched by entity_id or source_id) to a new state."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM registry_entities WHERE entity_id = ? OR source_id = ?",
                (entity_or_source_id, entity_or_source_id),
            ).fetchone()
            if row is None:
                raise KeyError(f"Registry entity not found: {entity_or_source_id}")

            entity_id = row["entity_id"]
            from_state = row["state"]
            approved_by = actor if to_state == MigrationState.APPROVED else row["approved_by"]
            approved_at = now if to_state == MigrationState.APPROVED else row["approved_at"]

            conn.execute(
                """
                UPDATE registry_entities
                SET state = ?, approved_by = ?, approved_at = ?, updated_at = ?
                WHERE entity_id = ?
                """,
                (to_state.value, approved_by, approved_at, now, entity_id),
            )
            self._append_audit(
                conn,
                entity_id,
                from_state,
                to_state.value,
                actor,
                comment,
                now,
            )
            updated = conn.execute(
                "SELECT * FROM registry_entities WHERE entity_id = ?",
                (entity_id,),
            ).fetchone()
        return self._row_to_record(updated)

    def approve(
        self,
        entity_or_source_id: str,
        actor: str,
        comment: str = "Approved for Target Revenue Cloud",
    ) -> RegistryRecord:
        """Approve a component or human-guided rule proposal."""
        return self.transition(
            entity_or_source_id,
            MigrationState.APPROVED,
            actor=actor,
            comment=comment,
        )

    def approved_proposal_ids(self) -> set[str]:
        """Return source_ids of all entities approved (or beyond) in the registry."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT source_id FROM registry_entities WHERE state IN (?, ?, ?, ?)",
                tuple(_PRESERVED_STATES),
            ).fetchall()
        return {row["source_id"] for row in rows}

    def list_records(self, state: MigrationState | None = None) -> list[RegistryRecord]:
        """List tracked registry entities, optionally filtered by state."""
        with self._connect() as conn:
            if state is not None:
                rows = conn.execute(
                    "SELECT * FROM registry_entities WHERE state = ? ORDER BY entity_id",
                    (state.value,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM registry_entities ORDER BY entity_id"
                ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def get_audit_log(self, entity_id: str | None = None) -> list[RegistryAuditEntry]:
        """Retrieve transition audit entries, optionally scoped to one entity."""
        with self._connect() as conn:
            if entity_id:
                rows = conn.execute(
                    "SELECT * FROM registry_audit_log WHERE entity_id = ? ORDER BY id",
                    (entity_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM registry_audit_log ORDER BY id").fetchall()
        return [
            RegistryAuditEntry(
                id=row["id"],
                entity_id=row["entity_id"],
                from_state=MigrationState(row["from_state"]) if row["from_state"] else None,
                to_state=MigrationState(row["to_state"]),
                actor=row["actor"],
                comment=row["comment"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
            )
            for row in rows
        ]
