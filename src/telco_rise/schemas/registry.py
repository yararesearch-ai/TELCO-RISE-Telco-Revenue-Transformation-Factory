"""Schema 4: Migration Control Plane registry and audit log contracts."""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class MigrationState(StrEnum):
    """Lifecycle states from §10.3 of the TELCO RISE Blueprint."""

    DISCOVERED = "discovered"
    ANALYSED = "analysed"
    MAPPED = "mapped"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REWORK = "rework"
    MIGRATED = "migrated"
    RECONCILED = "reconciled"
    SIGNED_OFF = "signed_off"


class RegistryRecord(BaseModel):
    """Tracked migration state for a single discovered or mapped component."""

    tenant_id: str = "default"
    entity_id: str
    source_id: str
    entity_kind: str
    name: str
    estate_name: str
    state: MigrationState
    target_capability: str
    requires_human_approval: bool = False
    approved_by: str | None = None
    approved_at: datetime | None = None
    notes: str = ""
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RegistryAuditEntry(BaseModel):
    """Immutable audit trail entry for a state transition."""

    id: int | None = None
    tenant_id: str = "default"
    entity_id: str
    from_state: MigrationState | None = None
    to_state: MigrationState
    actor: str
    comment: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
