import json
import logging

from app.core.logging import JsonFormatter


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


def test_health_endpoint_echoes_supplied_correlation_id(client) -> None:
    resp = client.get("/api/v1/health", headers={"X-Correlation-Id": "my-corr-id"})
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-Id"] == "my-corr-id"


def test_health_endpoint_generates_correlation_id_when_absent(client) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-Id"]


def test_metrics_endpoint_tracks_requests(client) -> None:
    client.get("/api/v1/health")
    client.get("/api/v1/health")

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    body = metrics_resp.text
    assert "sip_http_requests_total" in body
    assert 'path="/api/v1/health"' in body
