import json
import logging

from app.core.logging import CorrelationIdFilter, JsonFormatter, correlation_id_var


def test_json_formatter_emits_valid_structured_json() -> None:
    record = logging.LogRecord(
        name="sip.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="something happened",
        args=(),
        exc_info=None,
    )
    record.correlation_id = "corr-123"

    formatted = JsonFormatter().format(record)
    payload = json.loads(formatted)

    assert payload["level"] == "INFO"
    assert payload["logger"] == "sip.test"
    assert payload["message"] == "something happened"
    assert payload["correlation_id"] == "corr-123"
    assert "timestamp" in payload


def test_correlation_id_filter_reads_from_contextvar() -> None:
    record = logging.LogRecord(
        name="sip.test", level=logging.INFO, pathname=__file__, lineno=1,
        msg="hi", args=(), exc_info=None,
    )
    token = correlation_id_var.set("ctx-corr-1")
    try:
        CorrelationIdFilter().filter(record)
    finally:
        correlation_id_var.reset(token)

    assert record.correlation_id == "ctx-corr-1"


def test_correlation_id_filter_defaults_to_none_outside_a_request() -> None:
    record = logging.LogRecord(
        name="sip.test", level=logging.INFO, pathname=__file__, lineno=1,
        msg="hi", args=(), exc_info=None,
    )
    CorrelationIdFilter().filter(record)
    assert record.correlation_id is None


def test_health_endpoint_echoes_supplied_correlation_id(client) -> None:
    resp = client.get("/api/v1/health", headers={"X-Correlation-Id": "my-corr-id"})
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-Id"] == "my-corr-id"


def test_health_endpoint_generates_correlation_id_when_absent(client) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-Id"]


def test_access_log_line_is_auto_tagged_with_request_correlation_id(client, caplog) -> None:
    with caplog.at_level(logging.INFO):
        resp = client.get("/api/v1/health", headers={"X-Correlation-Id": "test-corr-xyz"})
    assert resp.status_code == 200

    access_records = [r for r in caplog.records if r.name == "sip.access"]
    assert len(access_records) == 1
    # Set by CorrelationIdFilter automatically — the access log call site
    # never passes extra={"correlation_id": ...} itself.
    assert access_records[0].correlation_id == "test-corr-xyz"
    assert "GET /api/v1/health -> 200" in access_records[0].getMessage()


def test_metrics_endpoint_tracks_requests_and_latency(client) -> None:
    client.get("/api/v1/health")
    client.get("/api/v1/health")

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    body = metrics_resp.text
    assert "sip_http_requests_total" in body
    assert "sip_http_request_duration_seconds" in body
    assert 'path="/api/v1/health"' in body
