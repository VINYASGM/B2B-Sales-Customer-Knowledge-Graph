"""Stage 2 tenant-context propagation and unsafe-default removal tests."""
from __future__ import annotations

import inspect
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.core.db import RLSContext, apply_rls_context
from app.graph.contracts import AuthContext, PossibleMatchCase, PossibleMatchSide
from app.graph.postgres_repo import OIDCTokenVerifierAdapter, PostgresGraphRepository
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_client(repo: InMemoryGraphRepository | None = None) -> tuple[TestClient, LocalOIDCDevStub, InMemoryGraphRepository]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-stage2-tenant-context",
    )
    active_repo = repo or InMemoryGraphRepository(seed=True)
    app = create_app(
        repo=active_repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), LocalOIDCDevStub(settings=settings), active_repo


def test_postgres_repo_methods_have_no_tenant_demo_default() -> None:
    for method_name in (
        "adjudicate_match",
        "rollback_match",
        "create_flag",
        "resolve_flag",
        "approve_draft",
    ):
        sig = inspect.signature(getattr(PostgresGraphRepository, method_name))
        assert "tenant_id" not in sig.parameters
        assert "auth" in sig.parameters
        assert sig.parameters["auth"].default is inspect.Parameter.empty


def test_bind_rls_rejects_missing_or_empty_tenant_id() -> None:
    conn = MagicMock()
    with pytest.raises(ValueError, match="tenant_id"):
        PostgresGraphRepository._bind_rls(
            conn,
            AuthContext(subject_id="u-1", tenant_id="", scopes=["ckg:read"]),
        )
    with pytest.raises(ValueError, match="tenant_id"):
        PostgresGraphRepository._bind_rls(
            conn,
            AuthContext(subject_id="u-1", tenant_id="   ", scopes=["ckg:read"]),
        )
    conn.execute.assert_not_called()


@pytest.mark.asyncio
async def test_apply_rls_context_rejects_empty_tenant_id() -> None:
    session = MagicMock()
    with pytest.raises(ValueError, match="tenant_id"):
        await apply_rls_context(session, RLSContext(tenant_id="", user_id="u-1"))


def test_rest_mutations_propagate_authenticated_tenant_and_isolate_tenants() -> None:
    repo = InMemoryGraphRepository(seed=True)
    client, stub, _ = _make_client(repo)

    tenant_a_auth = AuthContext(
        subject_id="steward-a",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    repo.upsert_match(
        PossibleMatchCase(
            id="pm-tenant-a",
            confidence=0.88,
            reason="Shared PAN",
            left=PossibleMatchSide(name="Alpha Robotics", source="crm", pan="AAACA1111A", gstin="27AAACA1111A1Z1", city="Pune", email="a@alpha.in"),
            right=PossibleMatchSide(name="Alpha Robotics Pvt", source="tally", pan="AAACA1111A", gstin="27AAACA1111A1Z1", city="Pune", email="b@alpha.in"),
            survivorship_winner="left",
            status="pending",
        ),
        tenant_a_auth,
    )

    token_a = stub.issue_token(
        user_id="steward-a",
        tenant_id="tenant-a",
        roles=["steward"],
        scopes=["ckg:read", "ckg:steward", "ckg:draft:approve"],
    )
    token_b = stub.issue_token(
        user_id="steward-b",
        tenant_id="tenant-b",
        roles=["steward"],
        scopes=["ckg:read", "ckg:steward"],
    )

    # Create account in tenant-a so list_flags includes flags for that account
    acc_resp = client.post(
        "/api/accounts",
        json={"name": "Alpha Robotics Pvt Ltd", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert acc_resp.status_code == 201
    acc_id_a = acc_resp.json()["createdAccountIds"][0]

    # Tenant A creates flag; Tenant B cannot read or resolve it
    flag_resp = client.post(
        "/api/stewardship/flags",
        json={
            "accountId": acc_id_a,
            "accountName": "Alpha Robotics Pvt Ltd",
            "claimLabel": "GSTIN",
            "note": "Check branch",
            "reportedBy": "steward-a",
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert flag_resp.status_code == 201
    flag_id = flag_resp.json()["id"]

    assert client.get("/api/stewardship/flags", headers={"Authorization": f"Bearer {token_b}"}).json() == []
    assert client.post(f"/api/stewardship/flags/{flag_id}/resolve", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404
    assert client.post(f"/api/stewardship/flags/{flag_id}/resolve", headers={"Authorization": f"Bearer {token_a}"}).status_code == 200

    # Tenant B cannot adjudicate or rollback Tenant A's match
    assert client.post(
        "/api/stewardship/matches/pm-tenant-a/adjudicate",
        json={"decision": "split"},
        headers={"Authorization": f"Bearer {token_b}"},
    ).status_code == 404
    assert client.post(
        "/api/stewardship/matches/pm-tenant-a/adjudicate",
        json={"decision": "split"},
        headers={"Authorization": f"Bearer {token_a}"},
    ).status_code == 200
    assert client.post(
        "/api/stewardship/matches/pm-tenant-a/rollback",
        headers={"Authorization": f"Bearer {token_b}"},
    ).status_code == 404

    # Draft approval records authenticated tenant_id, never tenant-demo
    draft_resp = client.post("/api/drafts/draft-a-1/approve", headers={"Authorization": f"Bearer {token_a}"})
    assert draft_resp.status_code == 200
    assert ("tenant-a", "draft-a-1") in repo._approved_drafts
    assert ("tenant-demo", "draft-a-1") not in repo._approved_drafts


def test_territory_restrictions_preserved_for_non_admin_rep() -> None:
    repo = InMemoryGraphRepository(seed=True)
    ka_rep = AuthContext(
        subject_id="rep-ka",
        tenant_id="tenant-demo",
        territories=["KA-BLR"],
        scopes=["ckg:read"],
        is_admin=False,
    )
    mh_accounts = [a for a in repo.list_accounts(ka_rep) if a.territory == "MH-27"]
    assert mh_accounts == []
