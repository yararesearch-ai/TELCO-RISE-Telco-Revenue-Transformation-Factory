"""Schema 8: Asset, contract, and billing reconciliation contracts."""

from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel


class AssetDisposition(StrEnum):
    """Migration disposition for an existing CPQ contract/subscription/asset."""

    MIGRATE_ACTIVE_ASSET = "migrate_active_asset"
    MIGRATE_ON_RENEWAL = "migrate_on_renewal"
    ARCHIVE_ONLY = "archive_only"
    RECONCILIATION_HOLD = "reconciliation_hold"


class ReconciliationStatus(StrEnum):
    """Financial parity between CPQ contract MRC and billing schedule MRC."""

    RECONCILED = "reconciled"
    VARIANCE_DETECTED = "variance_detected"
    ARCHIVED = "archived"


class ContractReconciliationItem(BaseModel):
    """Reconciliation result for a single CPQ contract and its billing schedule."""

    contract_id: str
    account_name: str
    primary_sku: str
    disposition: AssetDisposition
    status: ReconciliationStatus
    cpq_mrc: Decimal
    billing_mrc: Decimal
    variance_mrc: Decimal
    notes: str


class ReconciliationReport(BaseModel):
    """Estate-wide contract, asset, and billing reconciliation summary."""

    estate_name: str
    total_contracts: int
    active_migrate_count: int
    renewal_cohort_count: int
    archive_only_count: int
    variance_count: int
    total_cpq_mrc: Decimal
    total_billing_mrc: Decimal
    total_variance_mrc: Decimal
    items: list[ContractReconciliationItem]
