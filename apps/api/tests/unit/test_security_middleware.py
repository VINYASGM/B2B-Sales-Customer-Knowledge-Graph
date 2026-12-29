"""Phase A2 RED tests: security headers, 25MB payload limit, rate limiting, and Caddyfile rules."""
from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app

ROOT_DIR = Path(__file__).resolve().parents[4]
CADDYFILE = ROOT_DIR / "deploy" / "Caddyfile"


@pytest.mark.asyncio
async def test_responses_include_mandatory_security_headers() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "max-age=" in resp.headers.get("strict-transport-security", "")


@pytest.mark.asyncio
async def test_oversized_onboarding_ingest_returns_413() -> None:
    app = create_app(max_request_bytes=128)
    oversized = "x" * 512
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/onboarding/ingest",
            json={"content": oversized, "format": "json", "sourceSystem": "shadow_upload"},
        )
    assert resp.status_code == 413
    assert resp.headers.get("x-content-type-options") == "nosniff"


@pytest.mark.asyncio
async def test_rate_limit_blocks_excess_requests_with_429() -> None:
    app = create_app(rate_limit_per_minute=2)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r1 = await client.get("/api/accounts")
        r2 = await client.get("/api/accounts")
        r3 = await client.get("/api/accounts")
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert "retry-after" in r3.headers


def test_caddyfile_enforces_security_headers_and_body_limit() -> None:
    src = CADDYFILE.read_text(encoding="utf-8")
    assert "Strict-Transport-Security" in src
    assert "X-Content-Type-Options" in src
    assert "X-Frame-Options" in src
    assert "Referrer-Policy" in src
    assert "Content-Security-Policy" in src
    assert "max_size 25MB" in src
