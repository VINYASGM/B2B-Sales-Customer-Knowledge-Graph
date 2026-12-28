"""Role/scope boundary tests for first-party browser tokens."""
from __future__ import annotations

import time

import jwt
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _setup() -> tuple[TestClient, LocalOIDCDevStub, Settings, InMemoryGraphRepository]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/realms/thinkgraph",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="phase9-role-scope-boundary-test-secret",
        audit_hmac_secret="phase9-role-scope-boundary-audit-secret",
    )
    repo = InMemoryGraphRepository(seed=True)
    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), LocalOIDCDevStub(settings=settings), settings, repo


PRIVILEGED_REQUESTS = [
    ("POST", "/api/accounts", {"name": "Blocked Viewer Co", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"}),
    ("POST", "/api/onboarding/ingest", {"content": "[]", "format": "json"}),
    ("POST", "/api/stewardship/matches/pm-1/adjudicate", {"decision": "split"}),
    ("POST", "/api/stewardship/matches/pm-1/rollback", None),
    ("POST", "/api/stewardship/flags/flag-1/resolve", None),
    ("POST", "/api/drafts/acc-1/approve", None),
]


def test_viewer_cannot_exercise_privileged_scopes_even_when_token_contains_them() -> None:
    client, stub, _, _ = _setup()
    viewer = stub.issue_token(
        user_id="viewer-1",
        tenant_id="tenant-demo",
        roles=["viewer"],
        territories=["MH-27"],
        scopes=["ckg:read", "ckg:steward", "ckg:draft:approve"],
    )
    headers = {"Authorization": f"Bearer {viewer}"}

    for method, path, body in PRIVILEGED_REQUESTS:
        resp = client.request(method, path, json=body, headers=headers)
        assert resp.status_code == 403, f"Expected role 403 for {method} {path}, got {resp.status_code}"


def test_steward_role_is_sufficient_without_privileged_scope_and_roles_propagate() -> None:
    client, stub, settings, _ = _setup()
    steward_token = stub.issue_token(
        user_id="steward-1",
        tenant_id="tenant-other",
        roles=["steward"],
        scopes=["ckg:read"],
    )
    context = OIDCTokenVerifierAdapter(settings=settings).verify_bearer(
        steward_token,
        settings.oidc_audience,
        "ckg:read",
    )
    assert context.roles == ["steward"]

    created = client.post(
        "/api/accounts",
        json={"name": "Allowed Steward Co", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"},
        headers={"Authorization": f"Bearer {steward_token}"},
    )
    assert created.status_code == 201


def test_rep_can_approve_draft_with_read_scope_but_viewer_cannot_even_with_privileged_scope() -> None:
    client, stub, _, repo = _setup()
    rep = stub.issue_token(
        user_id="rep-1",
        tenant_id="tenant-demo",
        roles=["rep"],
        territories=["MH-27"],
        scopes=["ckg:read"],
    )
    viewer = stub.issue_token(
        user_id="viewer-1",
        tenant_id="tenant-demo",
        roles=["viewer"],
        territories=["MH-27"],
        scopes=["ckg:read", "ckg:draft:approve"],
    )

    draft_id = "bajaj-precision-robotics"
    rep_resp = client.post(
        f"/api/drafts/{draft_id}/approve",
        headers={"Authorization": f"Bearer {rep}"},
    )
    assert rep_resp.status_code == 200
    assert ("tenant-demo", draft_id) in repo._approved_drafts

    viewer_resp = client.post(
        f"/api/drafts/{draft_id}/approve",
        headers={"Authorization": f"Bearer {viewer}"},
    )
    assert viewer_resp.status_code == 403
    assert "role" in viewer_resp.text.lower()
    assert ("tenant-demo", draft_id) in repo._approved_drafts


def test_unknown_roles_are_filtered_and_missing_roles_default_to_viewer() -> None:
    client, _, settings, _ = _setup()
    now = int(time.time())
    token = jwt.encode(
        {
            "iss": settings.oidc_issuer,
            "sub": "viewer-no-role",
            "tenant_id": "tenant-demo",
            "aud": settings.oidc_audience,
            "iat": now,
            "exp": now + 300,
            "territories": ["MH-27"],
            "roles": ["default-roles-thinkgraph", "offline_access"],
            "scope": "ckg:read ckg:steward",
        },
        settings.oidc_dev_stub_secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}

    list_resp = client.get("/api/accounts", headers=headers)
    assert list_resp.status_code == 200

    create_resp = client.post(
        "/api/accounts",
        json={"name": "Blocked Default Role Co", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"},
        headers=headers,
    )
    assert create_resp.status_code == 403
    assert "role" in create_resp.text.lower()
