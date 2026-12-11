"""Unit and API tests for structured execution observability."""

from fastapi.testclient import TestClient

from telco_rise.api.app import app
from telco_rise.observability import execution_span, recent_execution_events


def test_execution_span_redacts_secrets_and_records_events() -> None:
    with execution_span(
        "test.discovery",
        trace_id="trace1234567890",
        attributes={"family": "Enterprise Connectivity", "api_key": "sk-secret"},
    ) as tid:
        assert tid == "trace1234567890"

    events = recent_execution_events(limit=5)
    matching = [e for e in events if e.trace_id == "trace1234567890"]
    assert matching
    assert matching[0].operation == "test.discovery"
    assert matching[0].status == "ok"
    assert matching[0].attributes["api_key"] == "[REDACTED]"


def test_api_propagates_trace_header_and_exposes_events() -> None:
    client = TestClient(app)
    res = client.get("/api/health", headers={"X-Trace-Id": "reqtrace001"})
    assert res.status_code == 200
    assert res.headers["X-Trace-Id"] == "reqtrace001"

    logs = client.get("/api/observability/events?limit=10")
    assert logs.status_code == 200
    payload = logs.json()
    assert any(item["trace_id"] == "reqtrace001" for item in payload)
