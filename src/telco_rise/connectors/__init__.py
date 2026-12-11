"""External platform connectors for TELCO RISE."""

from telco_rise.connectors.salesforce import (
    SalesforceCLIConnector,
    SalesforceCLIError,
    write_snapshot_dir,
)

__all__ = [
    "SalesforceCLIConnector",
    "SalesforceCLIError",
    "write_snapshot_dir",
]
