"""Deterministic PII and credential redaction for Salesforce metadata snapshots."""

import re
from typing import Any

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s\-()]{7,}\d)(?!\w)")
_BEARER_RE = re.compile(r"(?i)\b(?:Bearer|OAuth|SessionId)\s+[A-Za-z0-9._!~+/=-]{12,}\b")
_SF_TOKEN_RE = re.compile(r"\b00D[A-Za-z0-9]{12,15}![A-Za-z0-9._]{20,}\b")


def redact_text(value: str) -> str:
    """Scrub emails, phone numbers, bearer headers, and Salesforce session tokens."""
    cleaned = _SF_TOKEN_RE.sub("[REDACTED_SF_TOKEN]", value)
    cleaned = _BEARER_RE.sub("[REDACTED_AUTH_HEADER]", cleaned)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    return cleaned


def redact_value(value: Any) -> Any:
    """Recursively redact strings inside dicts and lists."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {k: redact_value(v) for k, v in value.items()}
    return value


def redact_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return deep-redacted copies of Salesforce metadata/record dictionaries."""
    return [redact_value(rec) for rec in records]
