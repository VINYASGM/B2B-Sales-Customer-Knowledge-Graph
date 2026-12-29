"""Unit tests for Phase 8 Stage 2A production authentication fail-closed configuration."""
from __future__ import annotations

from typing import Literal

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_dev_stub_and_missing_jwks() -> None:
    with pytest.raises(ValidationError, match="OIDC dev stub must be disabled"):
        Settings(
            environment="production",
            airgapped_mode=True,
            oidc_dev_stub_enabled=True,
            audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
            oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
        )

    with pytest.raises(ValidationError, match="OIDC_JWKS_URL is required"):
        Settings(
            environment="production",
            airgapped_mode=False,
            llm_provider="bedrock",
            llm_region="ap-south-1",
            oidc_dev_stub_enabled=False,
            oidc_jwks_url="",
            audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
            oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
        )


def test_production_accepts_valid_jwks_and_overridden_secrets() -> None:
    cfg = Settings(
        environment="production",
        airgapped_mode=False,
        llm_provider="bedrock",
        llm_region="ap-south-1",
        oidc_dev_stub_enabled=False,
        oidc_jwks_url="https://idp.example.com/.well-known/jwks.json",
        audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
        oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
    )
    assert cfg.environment == "production"
    assert cfg.oidc_dev_stub_enabled is False


def test_dev_stub_defaults_off() -> None:
    cfg = Settings(
        audit_hmac_secret="dev-strong-audit-hmac-secret-32chars!",
    )
    assert cfg.oidc_dev_stub_enabled is False


def test_production_requires_jwks_even_when_airgapped() -> None:
    with pytest.raises(ValidationError, match="OIDC_JWKS_URL is required"):
        Settings(
            environment="production",
            airgapped_mode=True,
            oidc_dev_stub_enabled=False,
            oidc_jwks_url="",
            audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
            oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
        )


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_non_development_environments_reject_dev_stub(
    environment: Literal["development", "staging", "production"],
) -> None:
    with pytest.raises(ValidationError, match="OIDC dev stub must be disabled"):
        Settings(
            environment=environment,
            airgapped_mode=True,
            oidc_dev_stub_enabled=True,
            audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
            oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
        )


@pytest.mark.parametrize(
    "placeholder",
    [
        "dev-only-audit-hmac-secret-change-me",
        "change_me_audit_hmac_secret",
        "replace-with-audit-secret",
    ],
)
def test_production_rejects_placeholder_audit_hmac_secret(placeholder: str) -> None:
    with pytest.raises(ValidationError, match="AUDIT_HMAC_SECRET"):
        Settings(
            environment="production",
            airgapped_mode=True,
            oidc_dev_stub_enabled=False,
            oidc_jwks_url="http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs",
            audit_hmac_secret=placeholder,
            oidc_dev_stub_secret="prod-non-default-stub-secret-32chars!",
        )
