"""RED tests for Phase 5 completion: FR-H2 signed webhook, FR-H4 write-back exec/store, migration 0007."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    ContestedClusterInfo,
    DraftOutreach,
    HierarchyInfo,
)
from app.ingestion.writeback import (
    WriteBackFieldDiff,
    approve_writeback_plan,
    build_writeback_plan,
)
from app.main import create_app

API_DIR = Path(__file__).resolve().parents[2]


def _make_account(*, has_fire: bool = False, contested: bool = False) -> AccountRecord:
    return AccountRecord(
        id="acc-wb-exec-1",
        name="Apex Robotics Pvt Ltd",
        industry="Robotics",
        region="Pune",
        owner="Rohan",
        arr_inr_lakhs=42.0,
        tenant_id="tenant-demo",
        territory="MH-27",
        hierarchy=HierarchyInfo(
            commercial_group="Apex Group",
            legal_entity="Apex Robotics Pvt Ltd",
            pan="AABCB4821K",
            gstin="27AABCB4821K1Z4",
            site_name="Chakan",
        ),
        active_fire=ActiveFireInfo(
            has_fire=has_fire,
            ticket_id="ZD-991" if has_fire else None,
            summary="RMA open" if has_fire else None,
            severity="P1" if has_fire else None,
        ),
        contested_cluster=ContestedClusterInfo(is_contested=contested, resolution_version=2),
        draft_outreach=DraftOutreach(subject="S", body="B", target_stakeholder_id="stk-1"),
    )


def _sign(secret: str, timestamp: str, body: bytes) -> str:
    msg = f"{timestamp}.".encode("ascii") + body
    return "sha256=" + hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def test_webhook_fails_closed_when_secret_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CKG_WEBHOOK_SECRET", raising=False)
    app = create_app(storage_backend="memory")
    client = TestClient(app)
    resp = client.post(
        "/api/onboarding/webhooks/whatsapp_business",
        content=b'{"messageId":"w1","body":"Need JETSON-ORIN x 2"}',
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 503


def test_webhook_rejects_bad_signature_and_stale_timestamp(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "whsec-test-secret-0123456789abcdef"
    monkeypatch.setenv("CKG_WEBHOOK_SECRET", secret)
    app = create_app(storage_backend="memory")
    client = TestClient(app)
    raw = b'{"messageId":"w1","body":"Need JETSON-ORIN x 2"}'

    now_ts = str(int(time.time()))
    bad = client.post(
        "/api/onboarding/webhooks/whatsapp_business",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-CKG-Timestamp": now_ts,
            "X-CKG-Signature": "sha256=deadbeef",
        },
    )
    assert bad.status_code == 401

    stale_ts = str(int(time.time()) - 900)
    stale = client.post(
        "/api/onboarding/webhooks/whatsapp_business",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-CKG-Timestamp": stale_ts,
            "X-CKG-Signature": _sign(secret, stale_ts, raw),
        },
    )
    assert stale.status_code == 401


def test_webhook_accepts_valid_hmac_and_parses_bom_fire(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "whsec-test-secret-0123456789abcdef"
    monkeypatch.setenv("CKG_WEBHOOK_SECRET", secret)
    app = create_app(storage_backend="memory")
    client = TestClient(app)
    payload = {
        "tenantId": "tenant-demo",
        "messageId": "wa-99",
        "body": "URGENT line down RMA for JETSON-ORIN x 3 GSTIN 27AABCB4821K1Z4",
        "sender": "+919822011223",
    }
    raw = json.dumps(payload).encode("utf-8")
    ts = str(int(time.time()))
    resp = client.post(
        "/api/onboarding/webhooks/whatsapp_business",
        content=raw,
        headers={
            "Content-Type": "application/json",
            "X-CKG-Timestamp": ts,
            "X-CKG-Signature": _sign(secret, ts, raw),
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["sourceSystem"] == "whatsapp_business"
    assert data["messageKind"] == "operational_fire"
    assert data["activeFire"] is True
    assert data["bomItems"] == [{"part_number": "JETSON-ORIN", "quantity": 3}]
    assert data["gstins"] == ["27AABCB4821K1Z4"]


def test_execute_writeback_plan_replay_and_live_http() -> None:
    from app.ingestion.writeback import execute_writeback_plan

    acc = _make_account()
    plan = build_writeback_plan(
        account=acc,
        target_system="hubspot",
        diffs=[WriteBackFieldDiff(field="owner", before="Old", after="Rohan")],
    )

    # Unapproved plan must fail closed
    with pytest.raises(PermissionError, match="approved"):
        execute_writeback_plan(
            plan,
            account=acc,
            mode="replay",
        )

    approved = approve_writeback_plan(
        plan,
        approver_id="steward-1",
        expected_sha256=plan.plan_sha256,
        current_resolution_version=acc.contested_cluster.resolution_version,
    )

    # Replay mode succeeds without network
    replayed = execute_writeback_plan(approved, account=acc, mode="replay")
    assert replayed.status == "executed"
    assert replayed.execution_mode == "replay"
    assert replayed.executed_at is not None

    # Active fire opened after approval blocks execution
    fired = _make_account(has_fire=True)
    with pytest.raises(PermissionError, match="operational fire"):
        execute_writeback_plan(approved, account=fired, mode="replay")

    # Live HTTP push sends Idempotency-Key + Bearer token
    captured: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        captured.append(req)
        return httpx.Response(200, json={"id": "hs-99", "updated": True})

    live = execute_writeback_plan(
        approved,
        account=acc,
        mode="live",
        endpoint_url="https://api.hubapi.com/crm/v3/objects/companies/hs-99",
        api_token="tok-secret",
        transport=httpx.MockTransport(handler),
    )
    assert live.status == "executed"
    assert live.execution_mode == "live"
    assert len(captured) == 1
    assert captured[0].headers["authorization"] == "Bearer tok-secret"
    assert captured[0].headers["idempotency-key"] == approved.plan_sha256


def test_stewardship_writeback_execute_endpoint() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    prev = client.post(
        "/api/stewardship/writebacks/preview",
        json={
            "accountId": "bajaj-precision-robotics",
            "targetSystem": "hubspot",
            "diffs": [{"field": "notes", "before": "", "after": "Verified"}],
        },
    )
    assert prev.status_code == 201
    # bajaj-precision-robotics has active fire so blocked -> cannot approve/execute
    plan_blocked = prev.json()
    assert plan_blocked["status"] == "blocked"
    ex_blocked = client.post(
        f"/api/stewardship/writebacks/{plan_blocked['planId']}/execute",
        json={"mode": "replay"},
    )
    assert ex_blocked.status_code == 403

    accounts = client.get("/api/accounts").json()
    healthy = next(a for a in accounts if not a["activeFire"]["hasFire"] and not a["contestedCluster"]["isContested"])
    prev2 = client.post(
        "/api/stewardship/writebacks/preview",
        json={
            "accountId": healthy["id"],
            "targetSystem": "zoho_crm",
            "diffs": [{"field": "city", "before": "Bengaluru", "after": "Bengaluru"}],
        },
    )
    assert prev2.status_code == 201
    p = prev2.json()
    app_resp = client.post(
        f"/api/stewardship/writebacks/{p['planId']}/approve",
        json={"expectedSha256": p["planSha256"]},
    )
    assert app_resp.status_code == 200
    exec_resp = client.post(
        f"/api/stewardship/writebacks/{p['planId']}/execute",
        json={"mode": "replay"},
    )
    assert exec_resp.status_code == 200
    assert exec_resp.json()["status"] == "executed"


def test_migration_0007_declares_rls_and_single_head() -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0009_commerce_er_prospects_dpdp"]

    mig = (API_DIR / "alembic" / "versions" / "0007_writebacks_and_phase6_rls.py").read_text(
        encoding="utf-8"
    )
    for table in (
        "ckg_writeback_plans",
        "ckg_brief_snapshots",
        "ckg_account_notes",
        "ckg_decision_logs",
    ):
        assert table in mig
    assert "ENABLE ROW LEVEL SECURITY" in mig
    assert "FORCE ROW LEVEL SECURITY" in mig
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON" in mig
    assert "TO ckg_app" in mig
