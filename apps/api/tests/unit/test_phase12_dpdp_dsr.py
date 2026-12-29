"""Phase 12 tests: DPDP find-and-delete across email, phone, IP address & device ID."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_dpdp_dsr_lookup_and_erasure_preserves_business_orders() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    acc_before = client.get("/api/accounts/bajaj-precision-robotics").json()
    dev = acc_before["devices"][0]
    target_ip = dev["ipAddress"]
    order_total_before = sum(o["totalValueInr"] for o in acc_before["orders"])
    assert order_total_before > 0

    # Lookup by IP finds device + web sessions while retaining business orders
    pre = client.post(
        "/api/compliance/dsr/lookup",
        json={"identifier": target_ip, "identifierType": "ip_address"},
    )
    assert pre.status_code == 200
    pre_data = pre.json()
    assert len(pre_data["devices"]) >= 1
    assert pre_data["businessRecordsRetained"] > 0

    # Default scheduling enforces 48h waiting window -> immediate execute returns 409 Conflict
    sched_hold = client.post(
        "/api/compliance/erasure",
        json={"principalIdentifier": target_ip, "identifierType": "ip_address"},
    )
    assert sched_hold.status_code == 201
    early_exec = client.post(
        f"/api/compliance/erasure/{sched_hold.json()['erasureJobId']}/execute",
        json={"principalIdentifier": target_ip},
    )
    assert early_exec.status_code == 409

    # Dev proof mode: explicit backdated notice_sent_at allows clean end-to-end execution
    past_notice = (datetime.now(UTC) - timedelta(hours=50)).isoformat()
    sched_dev = client.post(
        "/api/compliance/erasure",
        json={
            "principalIdentifier": target_ip,
            "identifierType": "ip_address",
            "noticeSentAt": past_notice,
        },
    )
    assert sched_dev.status_code == 201
    done = client.post(
        f"/api/compliance/erasure/{sched_dev.json()['erasureJobId']}/execute",
        json={"principalIdentifier": target_ip},
    )
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    # Re-lookup confirms IP erased/tombstoned while business order total is intact
    post = client.post(
        "/api/compliance/dsr/lookup",
        json={"identifier": target_ip, "identifierType": "ip_address"},
    ).json()
    assert post["tombstoned"] is True
    assert len(post["devices"]) == 0

    acc_after = client.get("/api/accounts/bajaj-precision-robotics").json()
    order_total_after = sum(o["totalValueInr"] for o in acc_after["orders"])
    assert abs(order_total_after - order_total_before) < 0.01
    erased_dev = next(d for d in acc_after["devices"] if d["id"] == dev["id"])
    assert erased_dev["erased"] is True
    assert erased_dev["ipAddress"] is None
    assert erased_dev["typedCompanyName"] == dev["typedCompanyName"]


def test_dpdp_production_blocks_notice_sent_at_override(monkeypatch) -> None:
    prod_settings = Settings(
        environment="production",
        oidc_jwks_url="https://idp.example.invalid/.well-known/jwks.json",
        audit_hmac_secret="audit-hmac-key-for-prod-unit-test-9f8e7d6c",
    )
    monkeypatch.setattr("app.routers.compliance.get_settings", lambda: prod_settings)
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    resp = client.post(
        "/api/compliance/erasure",
        json={
            "principalIdentifier": "person@example.in",
            "identifierType": "email",
            "noticeSentAt": (datetime.now(UTC) - timedelta(hours=50)).isoformat(),
        },
    )
    assert resp.status_code == 403
