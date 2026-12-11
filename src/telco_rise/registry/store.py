"""SQLAlchemy-backed Migration Registry supporting SQLite and PostgreSQL."""

import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    select,
)
from sqlalchemy.engine import Engine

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

_metadata = MetaData()

_entities_table = Table(
    "registry_entities",
    _metadata,
    Column("entity_id", String(255), primary_key=True),
    Column("source_id", String(255), nullable=False),
    Column("entity_kind", String(64), nullable=False),
    Column("name", String(255), nullable=False),
    Column("estate_name", String(255), nullable=False),
    Column("state", String(64), nullable=False),
    Column("target_capability", String(255), nullable=False),
    Column("requires_human_approval", Boolean, nullable=False, default=False),
    Column("approved_by", String(255), nullable=True),
    Column("approved_at", DateTime(timezone=True), nullable=True),
    Column("notes", Text, nullable=False, default=""),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

_audit_table = Table(
    "registry_audit_log",
    _metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("entity_id", String(255), nullable=False),
    Column("from_state", String(64), nullable=True),
    Column("to_state", String(64), nullable=False),
    Column("actor", String(255), nullable=False),
    Column("comment", Text, nullable=False, default=""),
    Column("timestamp", DateTime(timezone=True), nullable=False),
)


class MigrationRegistry:
    """Persistent store for entity migration states (SQLite default, Postgres-ready)."""

    def __init__(
        self,
        db_path: Path = DEFAULT_REGISTRY_PATH,
        database_url: str | None = None,
    ) -> None:
        self.db_path = db_path
        url = database_url or os.environ.get("RISE_DATABASE_URL")
        if not url:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            url = f"sqlite:///{self.db_path}"
        self.database_url = url
        self.engine: Engine = create_engine(url, future=True)
        _metadata.create_all(self.engine)

    def _row_to_record(self, row: object) -> RegistryRecord:
        return RegistryRecord(
            entity_id=row.entity_id,  # type: ignore[attr-defined]
            source_id=row.source_id,  # type: ignore[attr-defined]
            entity_kind=row.entity_kind,  # type: ignore[attr-defined]
            name=row.name,  # type: ignore[attr-defined]
            estate_name=row.estate_name,  # type: ignore[attr-defined]
            state=MigrationState(row.state),  # type: ignore[attr-defined]
            target_capability=row.target_capability,  # type: ignore[attr-defined]
            requires_human_approval=bool(row.requires_human_approval),  # type: ignore[attr-defined]
            approved_by=row.approved_by,  # type: ignore[attr-defined]
            approved_at=row.approved_at,  # type: ignore[attr-defined]
            notes=row.notes or "",  # type: ignore[attr-defined]
            updated_at=row.updated_at,  # type: ignore[attr-defined]
        )

    def sync_from_graph(
        self,
        graph: EstateGraph,
        actor: str = "rise-discover",
    ) -> list[RegistryRecord]:
        """Upsert discovered estate nodes into the registry, preserving approvals."""
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            for node in graph.nodes:
                needs_approval = node.disposition == Disposition.REDESIGN_FOR_RC
                target_state = (
                    MigrationState.AWAITING_APPROVAL.value
                    if needs_approval
                    else MigrationState.ANALYSED.value
                )
                existing = conn.execute(
                    select(_entities_table.c.state).where(
                        _entities_table.c.entity_id == node.id
                    )
                ).first()

                if existing is None:
                    conn.execute(
                        _entities_table.insert().values(
                            entity_id=node.id,
                            source_id=node.source_id,
                            entity_kind=node.kind.value,
                            name=node.name,
                            estate_name=graph.estate_name,
                            state=target_state,
                            target_capability=node.target_rc_capability,
                            requires_human_approval=needs_approval,
                            notes=node.rationale,
                            updated_at=now,
                        )
                    )
                    conn.execute(
                        _audit_table.insert().values(
                            entity_id=node.id,
                            from_state=None,
                            to_state=target_state,
                            actor=actor,
                            comment="Synced from EstateGraph discovery",
                            timestamp=now,
                        )
                    )
                else:
                    current_state = existing.state
                    next_state = (
                        current_state if current_state in _PRESERVED_STATES else target_state
                    )
                    conn.execute(
                        _entities_table.update()
                        .where(_entities_table.c.entity_id == node.id)
                        .values(
                            name=node.name,
                            target_capability=node.target_rc_capability,
                            requires_human_approval=needs_approval,
                            state=next_state,
                            notes=node.rationale,
                            updated_at=now,
                        )
                    )
        return self.list_records()

    def sync_from_mapping(
        self,
        plan: RevenueCloudMappingPlan,
        actor: str = "rise-map",
    ) -> list[RegistryRecord]:
        """Mark mapped offers as `mapped` and human-guided rules as `awaiting_approval`."""
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            for offer in plan.offers:
                product_entity_id = f"product:{offer.sku}"
                row = conn.execute(
                    select(_entities_table.c.state).where(
                        _entities_table.c.entity_id == product_entity_id
                    )
                ).first()
                if row and row.state not in _PRESERVED_STATES:
                    conn.execute(
                        _entities_table.update()
                        .where(_entities_table.c.entity_id == product_entity_id)
                        .values(state=MigrationState.MAPPED.value, updated_at=now)
                    )
                    conn.execute(
                        _audit_table.insert().values(
                            entity_id=product_entity_id,
                            from_state=row.state,
                            to_state=MigrationState.MAPPED.value,
                            actor=actor,
                            comment="Mapped to TelcoOfferIR and Revenue Cloud PCM",
                            timestamp=now,
                        )
                    )

            for item in plan.human_review_items:
                row = conn.execute(
                    select(_entities_table.c.entity_id, _entities_table.c.state).where(
                        _entities_table.c.source_id == item.rule_id
                    )
                ).first()
                if row and row.state not in _PRESERVED_STATES:
                    conn.execute(
                        _entities_table.update()
                        .where(_entities_table.c.entity_id == row.entity_id)
                        .values(
                            state=MigrationState.AWAITING_APPROVAL.value,
                            requires_human_approval=True,
                            updated_at=now,
                        )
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
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            row = conn.execute(
                select(_entities_table).where(
                    (_entities_table.c.entity_id == entity_or_source_id)
                    | (_entities_table.c.source_id == entity_or_source_id)
                )
            ).first()
            if row is None:
                raise KeyError(f"Registry entity not found: {entity_or_source_id}")

            entity_id = row.entity_id
            from_state = row.state
            approved_by = actor if to_state == MigrationState.APPROVED else row.approved_by
            approved_at = now if to_state == MigrationState.APPROVED else row.approved_at

            conn.execute(
                _entities_table.update()
                .where(_entities_table.c.entity_id == entity_id)
                .values(
                    state=to_state.value,
                    approved_by=approved_by,
                    approved_at=approved_at,
                    updated_at=now,
                )
            )
            conn.execute(
                _audit_table.insert().values(
                    entity_id=entity_id,
                    from_state=from_state,
                    to_state=to_state.value,
                    actor=actor,
                    comment=comment,
                    timestamp=now,
                )
            )
            updated = conn.execute(
                select(_entities_table).where(_entities_table.c.entity_id == entity_id)
            ).first()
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
        with self.engine.begin() as conn:
            rows = conn.execute(
                select(_entities_table.c.source_id).where(
                    _entities_table.c.state.in_(tuple(_PRESERVED_STATES))
                )
            ).fetchall()
        return {row.source_id for row in rows}

    def list_records(self, state: MigrationState | None = None) -> list[RegistryRecord]:
        """List tracked registry entities, optionally filtered by state."""
        stmt = select(_entities_table).order_by(_entities_table.c.entity_id)
        if state is not None:
            stmt = stmt.where(_entities_table.c.state == state.value)
        with self.engine.begin() as conn:
            rows = conn.execute(stmt).fetchall()
        return [self._row_to_record(row) for row in rows]

    def get_audit_log(self, entity_id: str | None = None) -> list[RegistryAuditEntry]:
        """Retrieve transition audit entries, optionally scoped to one entity."""
        stmt = select(_audit_table).order_by(_audit_table.c.id)
        if entity_id:
            stmt = stmt.where(_audit_table.c.entity_id == entity_id)
        with self.engine.begin() as conn:
            rows = conn.execute(stmt).fetchall()
        return [
            RegistryAuditEntry(
                id=row.id,
                entity_id=row.entity_id,
                from_state=MigrationState(row.from_state) if row.from_state else None,
                to_state=MigrationState(row.to_state),
                actor=row.actor,
                comment=row.comment or "",
                timestamp=row.timestamp,
            )
            for row in rows
        ]
