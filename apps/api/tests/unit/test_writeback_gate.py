"""TDD tests for FR-H4 preview-gated connector write-back planner & approval gate."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.graph.contracts import AuthContext
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.ingestion.writeback import (
    WriteBackFieldDiff,
    approve_writeback_plan,
    build_writeback_plan,
)
from app.main import create_app


def _all_auth() -> AuthContext:
    return AuthContext(
        subject_id="steward-1",
        tenant_id="tenant-demo",
        roles=["steward"],
        scopes=["ckg:read", "ckg:write"],
        allow_unrestricted_territories=True,
    )


def test_writeback_plan_blocks_fire_contested_ghost_erasure_and_suppressed_email() -> None:
    repo = InMemoryGraphRepository(seed=True)
    accounts = {a.id: a for a in repo.list_accounts(_all_auth())}

    # bajaj-precision-robotics has active_fire=True
    bajaj = accounts["bajaj-precision-robotics"]
    fire_plan = build_writeback_plan(
        account=bajaj,
        target_system="hubspot",
        diffs=[
            WriteBackFieldDiff(field="payment_terms", before="Net-30", after="Net-60"),
            WriteBackFieldDiff(field="phone", before="+919876543210", after=None),
        ],
    )
    assert fire_plan.status == "blocked"
    assert any("fire" in r.lower() for r in fire_plan.blocked_reasons)
    assert any("ghost" in r.lower() for r in fire_plan.blocked_reasons)
    assert len(fire_plan.plan_sha256) == 64

    with pytest.raises(PermissionError, match="blocked"):
        approve_writeback_plan(
            fire_plan,
            approver_id="steward-1",
            expected_sha256=fire_plan.plan_sha256,
            current_resolution_version=bajaj.contested_cluster.resolution_version,
        )


def test_writeback_plan_approves_clean_diff_and_rejects_stale_hash_or_version() -> None:
    repo = InMemoryGraphRepository(seed=True)
    clean_account = next(
        a
        for a in repo.list_accounts(_all_auth())
        if not a.active_fire.has_fire and not a.contested_cluster.is_contested
    )
    plan = build_writeback_plan(
        account=clean_account,
        target_system="zoho_crm",
        diffs=[WriteBackFieldDiff(field="payment_terms", before="Net-30", after="Net-45")],
    )
    assert plan.status == "previewed"
    assert plan.blocked_reasons == []

    with pytest.raises(ValueError, match="sha256"):
        approve_writeback_plan(
            plan,
            approver_id="steward-1",
            expected_sha256="0" * 64,
            current_resolution_version=clean_account.contested_cluster.resolution_version,
        )

    with pytest.raises(ValueError, match="resolution_version"):
        approve_writeback_plan(
            plan,
            approver_id="steward-1",
            expected_sha256=plan.plan_sha256,
            current_resolution_version=clean_account.contested_cluster.resolution_version + 1,
        )

    approved = approve_writeback_plan(
        plan,
        approver_id="steward-1",
        expected_sha256=plan.plan_sha256,
        current_resolution_version=clean_account.contested_cluster.resolution_version,
    )
    assert approved.status == "approved"
    assert approved.approved_by == "steward-1"
    assert approved.approved_at is not None


def test_writeback_endpoints_enforce_roles_tenant_and_preview_hash() -> None:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-writeback-endpoints-only",
    )
    repo = InMemoryGraphRepository(seed=True)
    clean_account = next(
        a
        for a in repo.list_accounts(_all_auth())
        if not a.active_fire.has_fire and not a.contested_cluster.is_contested
    )
    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    stub = LocalOIDCDevStub(settings=settings)
    client = TestClient(app)

    req_body = {
        "accountId": clean_account.id,
        "targetSystem": "zoho_crm",
        "diffs": [{"field": "payment_terms", "before": "Net-30", "after": "Net-45"}],
    }
    assert client.post("/api/stewardship/writebacks/preview", json=req_body).status_code == 401

    viewer = stub.issue_token(
        user_id="viewer-1",
        tenant_id="tenant-demo",
        roles=["viewer"],
        scopes=["ckg:read"],
    )
    assert (
        client.post(
            "/api/stewardship/writebacks/preview",
            json=req_body,
            headers={"Authorization": f"Bearer {viewer}"},
        ).status_code
        == 403
    )

    steward = stub.issue_token(
        user_id="steward-1",
        tenant_id="tenant-demo",
        roles=["steward"],
        scopes=["ckg:read", "ckg:write"],
    )
    preview_res = client.post(
        "/api/stewardship/writebacks/preview",
        json=req_body,
        headers={"Authorization": f"Bearer {steward}"},
    )
    assert preview_res.status_code == 201
    preview = preview_res.json()
    assert preview["status"] == "previewed"

    bad_approve = client.post(
        f"/api/stewardship/writebacks/{preview['planId']}/approve",
        json={"expectedSha256": "f" * 64},
        headers={"Authorization": f"Bearer {steward}"},
    )
    assert bad_approve.status_code == 409

    ok_approve = client.post(
        f"/api/stewardship/writebacks/{preview['planId']}/approve",
        json={"expectedSha256": preview["planSha256"]},
        headers={"Authorization": f"Bearer {steward}"},
    )
    assert ok_approve.status_code == 200
    assert ok_approve.json()["status"] == "approved"
    assert ok_approve.json()["approvedBy"] == "steward-1"

    listing = client.get(
        "/api/stewardship/writebacks",
        headers={"Authorization": f"Bearer {steward}"},
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1
