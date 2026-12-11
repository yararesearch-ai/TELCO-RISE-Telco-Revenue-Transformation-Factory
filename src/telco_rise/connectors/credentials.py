"""Tenant-isolated encrypted Salesforce credential store using Fernet."""

import base64
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from pydantic import BaseModel

DEFAULT_CONNECTIONS_PATH = Path(".agent-runtime/tenant_connections.json")
_DEFAULT_KEY_FILE = Path(".agent-runtime/.rise_master.key")


class TenantConnectionSummary(BaseModel):
    """Redacted connection record safe for API and UI responses (never leaks secrets)."""

    tenant_id: str
    alias: str
    org_type: str = "sandbox"
    login_url: str
    username: str
    has_secret: bool = True
    updated_at: str


def _resolve_fernet(master_key: str | None = None) -> Fernet:
    raw = master_key or os.environ.get("RISE_CREDENTIAL_KEY")
    if raw:
        digest = hashlib.sha256(raw.encode("utf-8")).digest()
        return Fernet(base64.urlsafe_b64encode(digest))

    _DEFAULT_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if _DEFAULT_KEY_FILE.exists():
        key_bytes = _DEFAULT_KEY_FILE.read_bytes().strip()
    else:
        key_bytes = Fernet.generate_key()
        _DEFAULT_KEY_FILE.write_bytes(key_bytes)
        try:
            os.chmod(_DEFAULT_KEY_FILE, 0o600)
        except OSError:  # pragma: no cover
            pass
    return Fernet(key_bytes)


class TenantConnectionStore:
    """Stores tenant-scoped Salesforce OAuth/Connected App credentials encrypted at rest."""

    def __init__(
        self,
        store_path: Path = DEFAULT_CONNECTIONS_PATH,
        master_key: str | None = None,
    ) -> None:
        self.store_path = store_path
        self._fernet = _resolve_fernet(master_key)

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self.store_path.exists():
            return {}
        return json.loads(self.store_path.read_text(encoding="utf-8"))

    def _save(self, payload: dict[str, dict[str, Any]]) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def upsert_connection(
        self,
        *,
        tenant_id: str,
        alias: str,
        login_url: str,
        username: str,
        secret: str,
        org_type: str = "sandbox",
    ) -> TenantConnectionSummary:
        """Encrypt `secret` at rest and persist connection metadata scoped to `tenant_id`."""
        data = self._load()
        tenant_bucket = data.setdefault(tenant_id, {})
        encrypted_secret = self._fernet.encrypt(secret.encode("utf-8")).decode("ascii")
        now_iso = datetime.now(UTC).isoformat()
        tenant_bucket[alias] = {
            "tenant_id": tenant_id,
            "alias": alias,
            "org_type": org_type,
            "login_url": login_url,
            "username": username,
            "encrypted_secret": encrypted_secret,
            "updated_at": now_iso,
        }
        self._save(data)
        return TenantConnectionSummary(
            tenant_id=tenant_id,
            alias=alias,
            org_type=org_type,
            login_url=login_url,
            username=username,
            has_secret=True,
            updated_at=now_iso,
        )

    def list_connections(self, tenant_id: str) -> list[TenantConnectionSummary]:
        """Return redacted connections belonging exclusively to `tenant_id`."""
        bucket = self._load().get(tenant_id, {})
        return [
            TenantConnectionSummary(
                tenant_id=rec["tenant_id"],
                alias=rec["alias"],
                org_type=rec.get("org_type", "sandbox"),
                login_url=rec["login_url"],
                username=rec["username"],
                has_secret=bool(rec.get("encrypted_secret")),
                updated_at=rec["updated_at"],
            )
            for rec in sorted(bucket.values(), key=lambda x: x["alias"])
        ]

    def decrypt_secret(self, tenant_id: str, alias: str) -> str:
        """Decrypt the stored token strictly for the owning `tenant_id` and `alias`."""
        bucket = self._load().get(tenant_id, {})
        rec = bucket.get(alias)
        if not rec:
            raise KeyError(f"Connection '{alias}' not found for tenant '{tenant_id}'.")
        token = rec["encrypted_secret"].encode("ascii")
        return self._fernet.decrypt(token).decode("utf-8")
