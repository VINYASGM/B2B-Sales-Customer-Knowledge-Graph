"""Phase B2 RED tests: DPDP 22-language notices, 90-day grievances, 48h erasure + audit."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.mark.asyncio
async def test_compliance_notices_22_languages_and_invalid_language() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ok = await client.post(
            "/api/compliance/notices",
            json={
                "version": "v2.0",
                "languageCode": "hi",
                "noticeText": "डेटा संरक्षण सूचना",
                "section3cIiExempt": False,
            },
        )
        assert ok.status_code == 201
        assert ok.json()["languageCode"] == "hi"

        listed = await client.get("/api/compliance/notices")
        assert listed.status_code == 200
        assert any(n["languageCode"] == "hi" for n in listed.json())

        bad = await client.post(
            "/api/compliance/notices",
            json={"version": "v2.0", "languageCode": "xx", "noticeText": "bad"},
        )
        assert bad.status_code == 422


@pytest.mark.asyncio
async def test_compliance_grievances_90_day_sla_and_audit() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post(
            "/api/compliance/grievances",
            json={
                "principalIdentifier": "user@buyer.in",
                "identifierType": "email",
                "requestType": "erasure",
            },
        )
        assert created.status_code == 201
        body = created.json()
        submitted = datetime.fromisoformat(body["submittedAt"])
        due = datetime.fromisoformat(body["dueAt"])
        assert due == submitted + timedelta(days=90)
        assert "user@buyer.in" not in str(body)

        gid = body["grievanceId"]
        resolved = await client.post(f"/api/compliance/grievances/{gid}/resolve")
        assert resolved.status_code == 200
        assert resolved.json()["status"] == "resolved"

        audit = await client.get("/api/stewardship/audit")
        assert any(e["action"] == "compliance.grievance.submit" for e in audit.json())


@pytest.mark.asyncio
async def test_compliance_erasure_enforces_48h_wait_and_creates_tombstone() -> None:
    app = create_app()
    past_notice = (datetime.now(UTC) - timedelta(hours=49)).isoformat()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Premature execution blocked with 409
        fresh_job = await client.post(
            "/api/compliance/erasure",
            json={"principalIdentifier": "early@buyer.in", "identifierType": "email"},
        )
        assert fresh_job.status_code == 201
        early_id = fresh_job.json()["erasureJobId"]
        early_exec = await client.post(
            f"/api/compliance/erasure/{early_id}/execute",
            json={"principalIdentifier": "early@buyer.in"},
        )
        assert early_exec.status_code == 409

        # After 48h window, executes and creates tombstone
        ready_job = await client.post(
            "/api/compliance/erasure",
            json={
                "principalIdentifier": "purge@buyer.in",
                "identifierType": "email",
                "noticeSentAt": past_notice,
            },
        )
        assert ready_job.status_code == 201
        ready_id = ready_job.json()["erasureJobId"]
        done = await client.post(
            f"/api/compliance/erasure/{ready_id}/execute",
            json={"principalIdentifier": "purge@buyer.in"},
        )
        assert done.status_code == 200
        assert done.json()["status"] == "completed"
        assert app.state.suppression_store.is_tombstoned(
            tenant_id="tenant-demo",
            identifier="purge@buyer.in",
            identifier_type="email",
        )

        erasure_list = await client.get("/api/compliance/erasure")
        assert erasure_list.status_code == 200
        assert len(erasure_list.json()) >= 2


@pytest.mark.asyncio
async def test_compliance_connectors_returns_staleness_cards() -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/compliance/connectors")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) >= 3
        sources = {item["sourceSystem"] for item in items}
        assert "tally_prime" in sources
        assert "hubspot" in sources
        sample = items[0]
        assert "staleAfterHours" in sample
        assert "isStale" in sample
        assert "mode" in sample
