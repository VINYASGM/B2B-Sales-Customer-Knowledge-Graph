"""Stage 2D tests: fail-closed production territory claims and ckg:draft:approve scope."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub, build_protected_resource_metadata
from app.core.config import Settings
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ContestedClusterInfo,
    DraftOutreach,
    HierarchyInfo,
)
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.mcp.auth import LocalDevTokenVerifier


def _make_account(account_id: str, *, tenant_id: str = "tenant-a", territory: str = "KA-BLR") -> AccountRecord:
    return AccountRecord(
        id=account_id,
        name=f"Account {account_id}",
        industry="Industrial Automation",
        region="India",
        owner="Rep",
        arr_inr_lakhs=10.0,
        tenant_id=tenant_id,
        territory=territory,
        hierarchy=HierarchyInfo(
            commercial_group="Group",
            legal_entity=f"Account {account_id} Pvt Ltd",
            pan="AAACT1234A",
            gstin="27AAACT1234A1Z1",
            site_name="Main Site",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        draft_outreach=DraftOutreach(
            subject="Subject",
            body="Body",
            target_stakeholder_id="stk-1",
        ),
    )


def _setup_app() -> tuple[TestClient, LocalOIDCDevStub, Settings, InMemoryGraphRepository]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-stage2d-prod-claims",
    )
    repo = InMemoryGraphRepository(seed=False)
    admin_a = AuthContext(
        subject_id="admin-a",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    admin_b = AuthContext(
        subject_id="admin-b",
        tenant_id="tenant-b",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    repo.upsert_account(_make_account("acc-blr", tenant_id="tenant-a", territory="KA-BLR"), admin_a)
    repo.upsert_account(_make_account("acc-bom", tenant_id="tenant-a", territory="MH-BOM"), admin_a)
    repo.upsert_account(_make_account("acc-b-blr", tenant_id="tenant-b", territory="KA-BLR"), admin_b)

    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), LocalOIDCDevStub(settings=settings), settings, repo


def test_production_oidc_missing_empty_and_whitespace_territories_fail_closed() -> None:
    client, stub, settings, _ = _setup_app()

    # Raw JWT with no 'territories' claim at all
    now = datetime.now(timezone.utc)
    no_terr_jwt = jwt.encode(
        {
            "iss": settings.oidc_issuer,
            "sub": "rep-missing",
            "tenant_id": "tenant-a",
            "aud": settings.oidc_audience,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=30)).timestamp()),
            "roles": ["rep"],
            "scope": "ckg:read",
        },
        settings.oidc_dev_stub_secret,
        algorithm="HS256",
    )
    empty_terr_jwt = stub.issue_token(
        user_id="rep-empty",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=[],
        scopes=["ckg:read"],
    )
    ws_terr_jwt = stub.issue_token(
        user_id="rep-ws",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=["   "],
        scopes=["ckg:read"],
    )

    for tok in (no_terr_jwt, empty_terr_jwt, ws_terr_jwt):
        headers = {"Authorization": f"Bearer {tok}"}
        assert client.get("/api/accounts", headers=headers).json() == []
        assert client.get("/api/accounts/acc-blr", headers=headers).status_code == 404
        assert client.get("/api/accounts/acc-bom", headers=headers).status_code == 404

    # Valid territory claim -> limited to KA-BLR only (and never tenant-b)
    valid_blr = stub.issue_token(
        user_id="rep-blr",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=["KA-BLR"],
        scopes=["ckg:read"],
    )
    accs = client.get("/api/accounts", headers={"Authorization": f"Bearer {valid_blr}"}).json()
    assert [a["id"] for a in accs] == ["acc-blr"]

    # Verified admin/steward role -> bypasses territory within tenant-a only
    steward_tok = stub.issue_token(
        user_id="steward-a",
        tenant_id="tenant-a",
        roles=["steward"],
        territories=[],
        scopes=["ckg:read"],
    )
    steward_accs = client.get("/api/accounts", headers={"Authorization": f"Bearer {steward_tok}"}).json()
    assert {a["id"] for a in steward_accs} == {"acc-blr", "acc-bom"}


def test_local_dev_verifier_preserves_unrestricted_behavior() -> None:
    verifier = LocalDevTokenVerifier()
    ctx = verifier.verify_bearer("dev-local-token", "ckg-api", "ckg:read")
    assert ctx.allow_unrestricted_territories is True
    repo = InMemoryGraphRepository(seed=True)
    assert len(repo.list_accounts(ctx)) >= 2


def test_draft_approval_requires_draft_role_and_territory() -> None:
    client, stub, _, repo = _setup_app()
    assert "ckg:draft:approve" in build_protected_resource_metadata()["scopes_supported"]

    # A viewer with the privileged scope still cannot approve a draft because roles are authoritative.
    viewer_blr = stub.issue_token(
        user_id="viewer-blr",
        tenant_id="tenant-a",
        roles=["viewer"],
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:draft:approve"],
    )
    viewer_resp = client.post("/api/drafts/acc-blr/approve", headers={"Authorization": f"Bearer {viewer_blr}"})
    assert viewer_resp.status_code == 403
    assert "role" in viewer_resp.text.lower()
    assert ("tenant-a", "acc-blr") not in repo._approved_drafts

    # A rep with only ckg:read can approve an in-territory draft, but not out-of-territory or cross-tenant.
    approver_blr = stub.issue_token(
        user_id="rep-blr",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=["KA-BLR"],
        scopes=["ckg:read"],
    )
    assert (
        client.post("/api/drafts/acc-blr/approve", headers={"Authorization": f"Bearer {approver_blr}"}).status_code
        == 200
    )
    assert ("tenant-a", "acc-blr") in repo._approved_drafts

    assert (
        client.post("/api/drafts/acc-bom/approve", headers={"Authorization": f"Bearer {approver_blr}"}).status_code
        == 403
    )
    assert (
        client.post("/api/drafts/acc-b-blr/approve", headers={"Authorization": f"Bearer {approver_blr}"}).status_code
        == 403
    )
