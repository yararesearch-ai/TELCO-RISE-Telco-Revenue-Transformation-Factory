"""Structured JSON execution logging and optional OpenTelemetry span hooks."""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

try:
    from opentelemetry import trace as _otel_trace  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional telemetry extra
    _otel_trace = None

_TRACE_ID_CTX: ContextVar[str | None] = ContextVar("telco_rise_trace_id", default=None)
_SENSITIVE_KEYS = {"token", "api_key", "secret", "password", "authorization", "access_token"}


class ExecutionEvent(BaseModel):
    """Structured execution record emitted for API, CLI, and agent runs."""

    timestamp: str
    trace_id: str
    operation: str
    status: str = "ok"
    duration_ms: float
    otel_enabled: bool = False
    attributes: dict[str, Any] = Field(default_factory=dict)


class _JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        event = getattr(record, "execution_event", None)
        if isinstance(event, dict):
            payload.update(event)
        return json.dumps(payload, default=str)


def _build_logger() -> logging.Logger:
    logger = logging.getLogger("telco_rise.execution")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(_JsonLogFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


_LOGGER = _build_logger()
_RECENT_EVENTS: deque[ExecutionEvent] = deque(maxlen=200)


def current_trace_id() -> str:
    """Return the active trace ID or mint a new 16-hex-char correlation ID."""
    existing = _TRACE_ID_CTX.get()
    if existing:
        return existing
    fresh = uuid.uuid4().hex[:16]
    _TRACE_ID_CTX.set(fresh)
    return fresh


def _sanitize_attributes(attributes: dict[str, Any] | None) -> dict[str, Any]:
    if not attributes:
        return {}
    return {
        key: ("[REDACTED]" if key.lower() in _SENSITIVE_KEYS else value)
        for key, value in attributes.items()
    }


@contextmanager
def execution_span(
    operation: str,
    *,
    trace_id: str | None = None,
    attributes: dict[str, Any] | None = None,
) -> Iterator[str]:
    """Wrap an operation in a structured execution log and optional OTel span."""
    token = _TRACE_ID_CTX.set(trace_id or current_trace_id())
    active_trace_id = _TRACE_ID_CTX.get() or uuid.uuid4().hex[:16]
    safe_attrs = _sanitize_attributes(attributes)
    start = time.perf_counter()
    status = "ok"

    otel_cm = (
        _otel_trace.get_tracer("telco_rise").start_as_current_span(operation)
        if _otel_trace is not None
        else None
    )

    try:
        if otel_cm is not None:  # pragma: no cover
            with otel_cm:
                yield active_trace_id
        else:
            yield active_trace_id
    except Exception as exc:
        status = f"error:{type(exc).__name__}"
        raise
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        event = ExecutionEvent(
            timestamp=datetime.now(UTC).isoformat(),
            trace_id=active_trace_id,
            operation=operation,
            status=status,
            duration_ms=duration_ms,
            otel_enabled=_otel_trace is not None,
            attributes=safe_attrs,
        )
        _RECENT_EVENTS.append(event)
        _LOGGER.info(
            operation,
            extra={"execution_event": event.model_dump(mode="json")},
        )
        _TRACE_ID_CTX.reset(token)


def recent_execution_events(limit: int = 50) -> list[ExecutionEvent]:
    """Return the most recent structured execution events (newest first)."""
    items = list(_RECENT_EVENTS)
    return list(reversed(items[-max(1, limit) :]))
