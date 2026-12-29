"""TDD tests for FR-H6 Whitespace & Cross-Sell Account Landscape Matrix."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.graph.contracts import AuthContext, EpistemicKind, HierarchyTier
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.workflows.whitespace import build_whitespace_matrix


def _make_auth(
    *,
    tenant_id: str = "tenant-demo",
    territories: list[str] | None = None,
    roles: list[str] | None = None,
    allow_unrestricted_territories: bool = True,
) -> AuthContext:
    return AuthContext(
        subject_id="user-ae-1",
        tenant_id=tenant_id,
        roles=roles or ["rep"],
        scopes=["ckg:read"],
        territories=territories or [],
        allow_unrestricted_territories=allow_unrestricted_territories,
    )


def test_whitespace_matrix_computes_gaps_siblings_and_fire_gates() -> None:
    repo = InMemoryGraphRepository(seed=True)
    accounts = repo.list_accounts(_make_auth())
    matrix = build_whitespace_matrix(accounts)

    assert matrix.total_accounts == len(accounts)
    assert matrix.total_accounts >= 2
    assert matrix.total_arr_inr_lakhs == round(sum(a.arr_inr_lakhs for a in accounts), 2)

    by_id = {row.account_id: row for row in matrix.rows}
    bajaj = by_id["bajaj-precision-robotics"]
    assert bajaj.blocked_by_fire is True
    assert "hold outreach" in bajaj.recommended_play.lower()
    assert 0.0 <= bajaj.whitespace_score <= 1.0
    assert set(bajaj.active_categories).isdisjoint(set(bajaj.missing_categories))
    assert set(bajaj.present_departments).isdisjoint(set(bajaj.missing_buying_committee))

    # Every row checks real sibling/tax-unit graph nodes and excludes suppressed contacts
    for account in accounts:
        row = by_id[account.id]
        expected_units = sum(
            1
            for n in account.graph_nodes
            if n.tier in {HierarchyTier.TAX_UNIT, HierarchyTier.SITE_OR_LAB}
        )
        assert row.sibling_units == expected_units
        assert row.epistemic == EpistemicKind.OBSERVED_FACT
        suppressed_depts = {
            s.department.strip() for s in account.stakeholders if s.suppressed
        } - {s.department.strip() for s in account.stakeholders if not s.suppressed}
        assert suppressed_depts.isdisjoint(set(row.present_departments))

    assert matrix.blocked_by_fire_count == sum(1 for a in accounts if a.active_fire.has_fire)
    assert matrix.contested_count == sum(1 for a in accounts if a.contested_cluster.is_contested)
    assert matrix.high_opportunity_count == sum(
        1 for r in matrix.rows if r.whitespace_score >= 0.5 and not r.blocked_by_fire
    )


def test_whitespace_matrix_handles_empty_input() -> None:
    matrix = build_whitespace_matrix([])
    assert matrix.total_accounts == 0
    assert matrix.total_arr_inr_lakhs == 0.0
    assert matrix.blocked_by_fire_count == 0
    assert matrix.contested_count == 0
    assert matrix.high_opportunity_count == 0
    assert matrix.rows == []


def test_whitespace_endpoint_respects_auth_and_territory_scope() -> None:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-whitespace-matrix-only",
    )
    verifier = OIDCTokenVerifierAdapter(settings=settings)
    stub = LocalOIDCDevStub(settings=settings)
    repo = InMemoryGraphRepository(seed=True)
    app = create_app(
        repo=repo,
        token_verifier=verifier,
        storage_backend="memory",
        require_auth=True,
    )
    client = TestClient(app)

    unauth = client.get("/api/accounts/whitespace")
    assert unauth.status_code == 401

    token = stub.issue_token(
        user_id="ae-mh-only",
        tenant_id="tenant-demo",
        roles=["rep"],
        scopes=["ckg:read"],
        territories=["MH-27"],
    )
    resp = client.get(
        "/api/accounts/whitespace",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["totalAccounts"] == 1
    assert body["rows"][0]["accountId"] == "bajaj-precision-robotics"
    assert body["rows"][0]["blockedByFire"] is True
    assert "whitespaceScore" in body["rows"][0]
