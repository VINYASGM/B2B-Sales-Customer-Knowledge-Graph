"""Phase D1 RED tests: structlog JSON correlation IDs, PII redaction, and Prometheus /metrics."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


def test_pii_and_secret_redaction_processor() -> None:
    from app.core.observability import redact_sensitive_fields

    event = {
        "event": "request_completed",
        "email": "rohan@buyer.in",
        "phone": "+919876543210",
        "pan": "AABCB4821K",
        "authorization": "Bearer super-secret-jwt",
        "api_token": "tok_12345",
        "status_code": 200,
    }
    redacted = redact_sensitive_fields(None, "info", event)
    assert redacted["email"] == "[REDACTED]"
    assert redacted["phone"] == "[REDACTED]"
    assert redacted["pan"] == "[REDACTED]"
    assert redacted["authorization"] == "[REDACTED]"
    assert redacted["api_token"] == "[REDACTED]"
    assert redacted["status_code"] == 200


@pytest.mark.asyncio
async def test_request_id_propagation_and_prometheus_metrics_endpoint() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r_req = await client.get("/health", headers={"X-Request-ID": "req-trace-42"})
        assert r_req.status_code == 200
        assert r_req.headers.get("x-request-id") == "req-trace-42"

        r_auto = await client.get("/api/accounts")
        assert r_auto.status_code == 200
        assert r_auto.headers.get("x-request-id")

        app.state.metrics.record_llm_spend("tenant-demo", "ollama", "extraction", 6.5)
        app.state.metrics.record_bounce_gate_block("tenant-demo")

        metrics = await client.get("/metrics")
        assert metrics.status_code == 200
        assert "text/plain" in metrics.headers.get("content-type", "")
        text = metrics.text
        assert "ckg_http_requests_total" in text
        assert "ckg_http_request_duration_seconds" in text
        assert "ckg_llm_spend_inr_total" in text
        assert "ckg_bounce_gate_blocks_total" in text
