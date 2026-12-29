"""Live HTTP integration tests against FastAPI create_app() (using InMemoryGraphRepository)."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.mark.asyncio
async def test_live_http_health_accounts_and_validation() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["storageBackend"] in {"memory", "postgres"}

        accounts = await client.get("/api/accounts")
        assert accounts.status_code == 200
        acc_list = accounts.json()
        assert len(acc_list) >= 2
        first_id = acc_list[0]["id"]

        # Valid flag creation -> persisted in subsequent GET
        valid_res = await client.post(
            "/api/stewardship/flags",
            json={
                "accountId": first_id,
                "accountName": acc_list[0]["name"],
                "claimLabel": "GSTIN",
                "note": "Integration test flag",
                "reportedBy": "qa@codered26.in",
            },
        )
        assert valid_res.status_code == 201
        created_flag = valid_res.json()
        assert created_flag["status"] == "open"

        flags_res = await client.get("/api/stewardship/flags")
        assert flags_res.status_code == 200
        assert any(f["id"] == created_flag["id"] for f in flags_res.json())

        # Invalid payload -> 422 Unprocessable Entity
        invalid_res = await client.post("/api/stewardship/flags", json={"bad": "payload"})
        assert invalid_res.status_code == 422

        # Unknown account -> 404 Not Found
        not_found = await client.get("/api/accounts/nonexistent-account-id")
        assert not_found.status_code == 404


@pytest.mark.asyncio
async def test_live_http_territory_onboarding_and_stewardship_adjudication() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        onb = await client.post("/api/onboarding/preview", json={"sources": ["tally.csv"]})
        assert onb.status_code == 200
        assert onb.json()["zeroMutations"] is True

        tq = await client.post("/api/territory/query", json={"prompt": "Pune robotics"})
        assert tq.status_code == 200
        assert tq.json()["totalCount"] >= 1

        matches = (await client.get("/api/stewardship/matches")).json()
        if matches:
            m_id = matches[0]["id"]
            adj = await client.post(
                f"/api/stewardship/matches/{m_id}/adjudicate",
                json={"decision": "split"},
            )
            assert adj.status_code == 200
            assert adj.json() == {"id": m_id, "status": "split"}


def test_postgres_backend_fails_loudly_without_silent_memory_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://bad:bad@127.0.0.1:59999/nonexistent")
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        with pytest.raises(Exception):  # noqa: B017 — DB driver raises OperationalError/RuntimeError
            create_app(storage_backend="postgres")
    finally:
        get_settings.cache_clear()
