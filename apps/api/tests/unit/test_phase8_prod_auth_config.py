"""Unit tests for Phase 8 Stage 2A production authentication fail-closed configuration."""
from __future__ import annotations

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
