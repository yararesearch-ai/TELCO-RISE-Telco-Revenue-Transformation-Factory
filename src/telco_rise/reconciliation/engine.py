"""Decimal-exact CPQ contract, asset, and billing schedule reconciliation."""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from telco_rise.discovery.loader import load_estate_snapshot
from telco_rise.schemas.reconciliation import (
    AssetDisposition,
    ContractReconciliationItem,
    ReconciliationReport,
    ReconciliationStatus,
)

TWO_PLACES = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def reconcile_contracts_and_billing(
    source_dir: Path,
    contracts_path: Path | None = None,
    *,
    tolerance: Decimal = Decimal("0.01"),
    renewal_window_days: int = 60,
) -> ReconciliationReport:
    """Reconcile CPQ contracts/subscriptions against billing schedules using Decimal."""
    snapshot = load_estate_snapshot(source_dir)
    inactive_skus = {
        p["ProductCode"] for p in snapshot.products if not p.get("IsActive", True)
    }

    target_file = contracts_path or (source_dir / "contracts_and_assets.json")
    if not target_file.exists():
        raise FileNotFoundError(f"Contracts and assets file not found: {target_file}")

    records = json.loads(target_file.read_text(encoding="utf-8")).get("records", [])

    items: list[ContractReconciliationItem] = []
    total_cpq = Decimal("0.00")
    total_billing = Decimal("0.00")

    active_count = 0
    renewal_count = 0
    archive_count = 0
    variance_count = 0

    for rec in records:
        sku = rec["primary_sku"]
        cpq_mrc = _q(Decimal(str(rec["cpq_mrc"])))
        billing_mrc = _q(Decimal(str(rec["billing_mrc"])))
        variance_mrc = _q(billing_mrc - cpq_mrc)
        is_expired = str(rec.get("status", "")).lower() == "expired" or sku in inactive_skus
        days_to_renewal = int(rec.get("days_to_renewal", 365))

        if is_expired:
            disposition = AssetDisposition.ARCHIVE_ONLY
            status = ReconciliationStatus.ARCHIVED
            notes = (
                "Expired or retired SKU; retain in historical archive rather than Revenue Cloud."
            )
            archive_count += 1
        elif abs(variance_mrc) > tolerance:
            disposition = AssetDisposition.RECONCILIATION_HOLD
            status = ReconciliationStatus.VARIANCE_DETECTED
            notes = (
                f"Billing MRC differs from CPQ contract MRC by {variance_mrc}; "
                "resolve before AssetStatePeriod migration."
            )
            variance_count += 1
            total_cpq += cpq_mrc
            total_billing += billing_mrc
        elif 0 <= days_to_renewal <= renewal_window_days:
            disposition = AssetDisposition.MIGRATE_ON_RENEWAL
            status = ReconciliationStatus.RECONCILED
            notes = f"Renewal in {days_to_renewal} days; transition via Pattern 5 Hybrid Bridge."
            renewal_count += 1
            total_cpq += cpq_mrc
            total_billing += billing_mrc
        else:
            disposition = AssetDisposition.MIGRATE_ACTIVE_ASSET
            status = ReconciliationStatus.RECONCILED
            notes = "Reconciled cleanly; eligible for active AssetStatePeriod migration."
            active_count += 1
            total_cpq += cpq_mrc
            total_billing += billing_mrc

        items.append(
            ContractReconciliationItem(
                contract_id=rec["contract_id"],
                account_name=rec["account_name"],
                primary_sku=sku,
                disposition=disposition,
                status=status,
                cpq_mrc=cpq_mrc,
                billing_mrc=billing_mrc,
                variance_mrc=variance_mrc,
                notes=notes,
            )
        )

    total_cpq = _q(total_cpq)
    total_billing = _q(total_billing)
    total_variance = _q(total_billing - total_cpq)

    return ReconciliationReport(
        estate_name=snapshot.estate_name,
        total_contracts=len(items),
        active_migrate_count=active_count,
        renewal_cohort_count=renewal_count,
        archive_only_count=archive_count,
        variance_count=variance_count,
        total_cpq_mrc=total_cpq,
        total_billing_mrc=total_billing,
        total_variance_mrc=total_variance,
        items=items,
    )
