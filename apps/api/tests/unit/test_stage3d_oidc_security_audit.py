"""Stage 3D OIDC Identity and Security Audit regression tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub, OIDCResourceServer
from app.core.config import Settings, get_settings
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def test_staging_memory_rejects_local_dev_static_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Staging with memory backend must not fall back to LocalDevTokenVerifier('dev-local-token')."""
    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("OIDC_DEV_STUB_ENABLED", "true")
    monkeypatch.setenv("OIDC_DEV_STUB_SECRET", "staging-test-secret-at-least-16-chars")
    get_settings.cache_clear()
    try:
        app = create_app(repo=InMemoryGraphRepository(seed=True), storage_backend="memory")
        assert app.state.auth_required is True
        assert isinstance(app.state.token_verifier, OIDCTokenVerifierAdapter)

        client = TestClient(app)
        resp = client.get("/api/accounts", headers={"Authorization": "Bearer dev-local-token"})
        assert resp.status_code == 401
    finally:
        get_settings.cache_clear()


def test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none() -> None:
    """Verify exp, aud, iss, and alg=none rejection on LocalOIDCDevStub."""
    settings = Settings(
        environment="staging",
        airgapped_mode=True,
        oidc_issuer="https://idp.example.com",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="stage3d-audit-secret-32-chars-ok",
    )
    app = create_app(
        repo=InMemoryGraphRepository(seed=True),
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    client = TestClient(app)
    stub = LocalOIDCDevStub(settings=settings)

    # Expired token -> 401
    expired = stub.issue_token(
        user_id="u-1",
        tenant_id="tenant-demo",
        territories=["MH-27"],
        scopes=["ckg:read"],
        expires_minutes=-5,
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Wrong audience -> 401
    wrong_aud = stub.issue_token(
        user_id="u-1",
        tenant_id="tenant-demo",
        territories=["MH-27"],
        scopes=["ckg:read"],
        audience="other-api",
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {wrong_aud}"}).status_code == 401

    # Wrong issuer -> 401
    now = datetime.now(timezone.utc)
    wrong_iss = jwt.encode(
        {
            "iss": "https://evil.example.com",
            "sub": "u-1",
            "tenant_id": "tenant-demo",
            "aud": "ckg-api",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "scope": "ckg:read",
        },
        settings.oidc_dev_stub_secret,
        algorithm="HS256",
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {wrong_iss}"}).status_code == 401

    # alg=none -> 401
    alg_none = jwt.encode(
        {
            "iss": "https://idp.example.com",
            "sub": "u-1",
            "tenant_id": "tenant-demo",
            "aud": "ckg-api",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "scope": "ckg:read",
        },
        "",
        algorithm="none",
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {alg_none}"}).status_code == 401

    # Missing tenant_id -> 401
    missing_tenant = jwt.encode(
        {
            "iss": "https://idp.example.com",
            "sub": "u-1",
            "aud": "ckg-api",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "scope": "ckg:read",
        },
        settings.oidc_dev_stub_secret,
        algorithm="HS256",
    )
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {missing_tenant}"}).status_code == 401


def test_jwks_mode_rejects_hs256_algorithm_confusion(monkeypatch: pytest.MonkeyPatch) -> None:
    """When JWKS is configured (non-airgapped), HS256 tokens must be rejected (no algorithm confusion)."""
    settings = Settings(
        environment="production",
        airgapped_mode=False,
        oidc_issuer="https://idp.example.com",
        oidc_audience="ckg-api",
        oidc_jwks_url="https://idp.example.com/.well-known/jwks.json",
        oidc_dev_stub_enabled=False,
        oidc_dev_stub_secret="unused-prod-secret-min-16-chars",
    )
    server = OIDCResourceServer(settings)
    assert server._jwk_client is not None

    # Mock get_signing_key_from_jwt to return an HMAC/string key as in classic alg confusion tests
    class _FakeKey:
        key = "public-pem-or-jwks-material"

    monkeypatch.setattr(server._jwk_client, "get_signing_key_from_jwt", lambda _tok: _FakeKey())

    now = datetime.now(timezone.utc)
    hs256_token = jwt.encode(
        {
            "iss": "https://idp.example.com",
            "sub": "u-1",
            "tenant_id": "tenant-demo",
            "aud": "ckg-api",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "scope": "ckg:read",
        },
        "public-pem-or-jwks-material",
        algorithm="HS256",
    )

    with pytest.raises(Exception) as exc_info:
        server.verify_bearer(hs256_token, required_scopes=("ckg:read",))
    assert getattr(exc_info.value, "status_code", None) == 401
