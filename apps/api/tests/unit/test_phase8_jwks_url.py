"""Unit tests for Phase 8 Stage 2D Stage 2B trusted JWKS URL validation."""
from __future__ import annotations

import pytest

from app.core.auth import OIDCResourceServer, validate_jwks_url
from app.core.config import Settings


@pytest.mark.parametrize(
    ("url", "airgapped"),
    [
        ("http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("https://keycloak/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("https://idp.example.com/.well-known/jwks.json", False),
        ("http://localhost:8080/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("http://localhost:8080/realms/thinkgraph/protocol/openid-connect/certs", False),
        ("http://127.0.0.1:8080/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("http://[::1]:8080/realms/thinkgraph/protocol/openid-connect/certs", True),
    ],
)
def test_validate_jwks_url_accepts_trusted_urls(url: str, airgapped: bool) -> None:
    assert validate_jwks_url(url, airgapped_mode=airgapped) == url


@pytest.mark.parametrize(
    ("url", "airgapped"),
    [
        ("https://idp.example.com/.well-known/jwks.json", True),
        ("https://keycloak.evil.com/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("http://idp.example.com/jwks.json", True),
        ("http://idp.example.com/jwks.json", False),
        ("http://keycloak.evil.com/realms/thinkgraph/protocol/openid-connect/certs", True),
        ("https://user:pass@keycloak:8443/certs", True),
        ("http://user@localhost:8080/certs", True),
        ("not-a-valid-url", True),
        ("ftp://keycloak:8080/certs", True),
        ("https:///missing-host", True),
    ],
)
def test_validate_jwks_url_rejects_untrusted_or_malformed_urls(url: str, airgapped: bool) -> None:
    with pytest.raises(ValueError):
        validate_jwks_url(url, airgapped_mode=airgapped)


def test_oidc_resource_server_initializes_jwk_client_in_airgapped_mode_for_keycloak() -> None:
    cfg = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/realms/thinkgraph",
        oidc_jwks_url="http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs",
        oidc_dev_stub_enabled=False,
    )
    server = OIDCResourceServer(cfg)
    assert server._jwk_client is not None

    bad_cfg = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/realms/thinkgraph",
        oidc_jwks_url="http://keycloak.evil.com/certs",
        oidc_dev_stub_enabled=False,
    )
    with pytest.raises(ValueError):
        OIDCResourceServer(bad_cfg)
