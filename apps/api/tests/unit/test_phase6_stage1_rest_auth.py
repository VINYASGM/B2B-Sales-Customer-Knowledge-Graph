"""Stage 1 REST Authentication & Scope Enforcement tests."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings, get_settings
from app.graph.contracts import AuthContext
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_auth_enforced_client(
    *,
    repo: InMemoryGraphRepository | None = None,
) -> tuple[TestClient, LocalOIDCDevStub]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-stage1-rest-auth-only",
    )
    verifier = OIDCTokenVerifierAdapter(settings=settings)
    stub = LocalOIDCDevStub(settings=settings)
    app = create_app(
        repo=repo or InMemoryGraphRepository(seed=True),
        token_verifier=verifier,
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), stub


def test_production_environment_rejects_missing_or_invalid_tokens_and_allows_health(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("OIDC_DEV_STUB_ENABLED", "false")
    monkeypatch.setenv("OIDC_JWKS_URL", "https://idp.example.com/.well-known/jwks.json")
    monkeypatch.setenv("AIRGAPPED_MODE", "false")
    monkeypatch.setenv("AUDIT_HMAC_SECRET", "prod-strong-audit-hmac-secret-32chars!")
    get_settings.cache_clear()
    try:
        app = create_app(
            repo=InMemoryGraphRepository(seed=True),
            storage_backend="memory",
        )
        assert app.state.auth_required is True
        client = TestClient(app)

        # /health remains public and exposes no business data
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "storageBackend": "memory"}

        # Protected endpoints reject missing token with 401
        for method, path, body in [
            ("GET", "/api/accounts", None),
            ("GET", "/api/signals", None),
            ("GET", "/api/stewardship/matches", None),
            ("GET", "/api/stewardship/health", None),
            ("GET", "/api/stewardship/audit", None),
            ("GET", "/api/stewardship/flags", None),
            ("POST", "/api/territory/query", {"query": "Pune"}),
            ("POST", "/api/onboarding/preview", {"sources": ["tally.csv"]}),
            ("POST", "/api/accounts", {"name": "Test Co"}),
        ]:
            resp = client.request(method, path, json=body)
            assert resp.status_code == 401, f"Expected 401 for {method} {path}, got {resp.status_code}"

        # Malformed Authorization header -> 401
        malformed = client.get("/api/accounts", headers={"Authorization": "Basic abc123"})
        assert malformed.status_code == 401

        # Invalid bearer token -> 401
        invalid = client.get("/api/accounts", headers={"Authorization": "Bearer not.a.valid.jwt"})
        assert invalid.status_code == 401
    finally:
        get_settings.cache_clear()


def test_bearer_token_scopes_and_tenant_propagation() -> None:
    repo = InMemoryGraphRepository(seed=True)
    client, stub = _make_auth_enforced_client(repo=repo)

    # Missing token -> 401
    assert client.get("/api/accounts").status_code == 401

    # Expired token -> 401
    expired = stub.issue_token(
        user_id="rep-1",
        tenant_id="tenant-demo",
        scopes=["ckg:read"],
        expires_minutes=-5,
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Wrong audience -> 401
    wrong_aud = stub.issue_token(
        user_id="rep-1",
        tenant_id="tenant-demo",
        scopes=["ckg:read"],
        audience="wrong-api",
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {wrong_aud}"}).status_code == 401

    # Read-only token (ckg:read) with authorized territories succeeds on reads for tenant-demo
    read_token = stub.issue_token(
        user_id="rep-rohan",
        tenant_id="tenant-demo",
        roles=["rep"],
        territories=["MH-27", "TN-33"],
        scopes=["ckg:read"],
    )
    acc_resp = client.get("/api/accounts", headers={"Authorization": f"Bearer {read_token}"})
    assert acc_resp.status_code == 200
    assert len(acc_resp.json()) >= 2

    # Different tenant (tenant-other) sees isolated empty dataset (cannot see tenant-demo accounts)
    other_tenant_token = stub.issue_token(
        user_id="rep-other",
        tenant_id="tenant-other",
        roles=["admin"],
        scopes=["ckg:read", "ckg:steward"],
    )
    other_resp = client.get("/api/accounts", headers={"Authorization": f"Bearer {other_tenant_token}"})
    assert other_resp.status_code == 200
    assert other_resp.json() == []

    # Insufficient scope: read_token lacks ckg:steward -> 403 on steward mutation endpoints
    for method, path, body in [
        ("POST", "/api/accounts", {"name": "Blocked Co", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"}),
        ("POST", "/api/onboarding/ingest", {"content": "[]", "format": "json"}),
        ("POST", "/api/stewardship/matches/pm-1/adjudicate", {"decision": "split"}),
        ("POST", "/api/stewardship/matches/pm-1/rollback", None),
        ("POST", "/api/stewardship/flags/flag-1/resolve", None),
    ]:
        resp = client.request(
            method,
            path,
            json=body,
            headers={"Authorization": f"Bearer {read_token}"},
        )
        assert resp.status_code == 403, f"Expected 403 for {method} {path}, got {resp.status_code}"

    # Token with ckg:read + ckg:steward succeeds and propagates tenant & subject to audit
    steward_token = stub.issue_token(
        user_id="steward-meera",
        tenant_id="tenant-other",
        roles=["steward"],
        scopes=["ckg:read", "ckg:steward"],
    )
    create_resp = client.post(
        "/api/accounts",
        json={"name": "Tenant Other Robotics Pvt. Ltd.", "pan": "AAACT1234A", "gstin": "27AAACT1234A1Z1"},
        headers={"Authorization": f"Bearer {steward_token}"},
    )
    assert create_resp.status_code == 201

    # Verify created account is visible to tenant-other and NOT to tenant-demo
    other_after = client.get("/api/accounts", headers={"Authorization": f"Bearer {other_tenant_token}"}).json()
    assert len(other_after) == 1
    assert other_after[0]["tenantId"] == "tenant-other"

    demo_after = client.get("/api/accounts", headers={"Authorization": f"Bearer {read_token}"}).json()
    assert all(a["tenantId"] == "tenant-demo" for a in demo_after)

    # Verify audit event captured authenticated actor and tenant
    audit_other = client.get("/api/stewardship/audit", headers={"Authorization": f"Bearer {steward_token}"}).json()
    assert len(audit_other) == 1
    assert audit_other[0]["tenantId"] == "tenant-other"
    assert audit_other[0]["actorSubjectId"] == "steward-meera"
    assert audit_other[0]["action"] == "account.create"


def test_create_app_auth_configuration_matrix(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.mcp.auth import LocalDevTokenVerifier

    # 1. Production + require_auth=False -> rejected
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("OIDC_DEV_STUB_ENABLED", "false")
    monkeypatch.setenv("OIDC_JWKS_URL", "https://idp.example.com/.well-known/jwks.json")
    monkeypatch.setenv("AIRGAPPED_MODE", "false")
    monkeypatch.setenv("AUDIT_HMAC_SECRET", "prod-strong-audit-hmac-secret-32chars!")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="development \\+ memory"):
            create_app(repo=InMemoryGraphRepository(seed=False), storage_backend="memory", require_auth=False)
    finally:
        get_settings.cache_clear()

    # 2. PostgreSQL backend + require_auth=False -> rejected
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("OIDC_DEV_STUB_ENABLED", "true")
    monkeypatch.setenv("AIRGAPPED_MODE", "true")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="development \\+ memory"):
            create_app(repo=InMemoryGraphRepository(seed=False), storage_backend="postgres", require_auth=False)
    finally:
        get_settings.cache_clear()

    # 3. Staging + memory + unset require_auth -> authentication required with OIDC verifier
    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("OIDC_DEV_STUB_ENABLED", "false")
    monkeypatch.setenv("AIRGAPPED_MODE", "true")
    monkeypatch.setenv(
        "OIDC_JWKS_URL",
        "http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs",
    )
    get_settings.cache_clear()
    try:
        staging_app = create_app(repo=InMemoryGraphRepository(seed=True), storage_backend="memory")
        assert staging_app.state.auth_required is True
        assert isinstance(staging_app.state.token_verifier, OIDCTokenVerifierAdapter)
        assert TestClient(staging_app).get("/api/accounts").status_code == 401
    finally:
        get_settings.cache_clear()

    # 4. Development + memory + unset require_auth -> local dev behavior preserved
    monkeypatch.setenv("ENVIRONMENT", "development")
    get_settings.cache_clear()
    try:
        dev_app = create_app(repo=InMemoryGraphRepository(seed=True), storage_backend="memory")
        assert dev_app.state.auth_required is False
        assert TestClient(dev_app).get("/api/accounts").status_code == 200

        # 5. Development + memory + explicit require_auth=True -> authentication required
        dev_strict_app = create_app(
            repo=InMemoryGraphRepository(seed=True),
            storage_backend="memory",
            require_auth=True,
        )
        assert dev_strict_app.state.auth_required is True
        assert TestClient(dev_strict_app).get("/api/accounts").status_code == 401

        # 6. Development + memory + custom token verifier -> authentication required
        dev_verifier_app = create_app(
            repo=InMemoryGraphRepository(seed=True),
            storage_backend="memory",
            token_verifier=LocalDevTokenVerifier(),
        )
        assert dev_verifier_app.state.auth_required is True
        assert TestClient(dev_verifier_app).get("/api/accounts").status_code == 401
    finally:
        get_settings.cache_clear()
