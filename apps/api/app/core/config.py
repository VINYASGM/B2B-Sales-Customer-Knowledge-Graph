"""Core application configuration and environment invariants."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ALLOWED_INDIA_VPC_REGIONS = frozenset({"ap-south-1", "ap-south-2", "asia-south1"})
_PLACEHOLDER_SECRET_MARKERS = (
    "change_me",
    "change-me",
    "changeme",
    "replace-with",
    "replace_with",
    "dev-only",
    "placeholder",
    "not-a-secret",
)


def _looks_like_placeholder_secret(value: str) -> bool:
    lowered = value.strip().lower()
    return any(marker in lowered for marker in _PLACEHOLDER_SECRET_MARKERS)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "B2B Sales Customer Knowledge Graph API"
    environment: Literal["development", "staging", "production"] = "development"
    airgapped_mode: bool = True
    public_origin: str = "https://localhost"

    # Database (SQLAlchemy 2.0 Async + psycopg 3)
    database_url: str = "postgresql+psycopg://ckg_app:ckg_app_dev_only@localhost:5432/ckg"
    migration_database_url: str | None = None

    # Dedicated Embeddings Container (HuggingFace TEI)
    tei_base_url: str = "http://localhost:8080"
    tei_embedding_dims: int = 1024

    # LLM Routing (India-only VPC regions or local vLLM/Ollama in airgapped mode)
    llm_provider: Literal["local_vllm", "local_ollama", "bedrock", "vertex"] = "local_vllm"
    llm_region: str = "local"
    llm_base_url: str = ""
    llm_tenant_spend_cap_inr: float = Field(default=500.0, ge=0.0)

    # OIDC / OAuth 2.1 Resource Server (RFC 9728 / RFC 8707)
    oidc_issuer: str = "https://localhost/.well-known/oidc-dev"
    oidc_audience: str = "ckg-api"
    oidc_jwks_url: str = ""
    oidc_dev_stub_enabled: bool = False
    oidc_dev_stub_secret: str = Field(default="dev-only-change-in-production", min_length=16)

    # Pseudonymous Audit Log HMAC Secret & Cold Partition Archive
    audit_hmac_secret: str = Field(default="dev-only-audit-hmac-secret-change-me", min_length=16)
    audit_archive_dir: str = ""

    # HTTP Security Guards
    max_request_bytes: int = Field(default=25 * 1024 * 1024, ge=1)
    rate_limit_per_minute: int = Field(default=300, ge=1)

    @model_validator(mode="after")
    def validate_data_residency_and_security(self) -> Settings:
        if (
            not self.airgapped_mode
            and self.llm_provider in {"bedrock", "vertex"}
            and self.llm_region not in ALLOWED_INDIA_VPC_REGIONS
        ):
            raise ValueError(
                f"VPC LLM region '{self.llm_region}' violates India-only residency "
                f"(allowed: {sorted(ALLOWED_INDIA_VPC_REGIONS)})."
            )
        if self.environment in {"staging", "production"}:
            if self.oidc_dev_stub_enabled:
                raise ValueError(
                    f"OIDC dev stub must be disabled in {self.environment}."
                )
            if not self.oidc_jwks_url.strip():
                raise ValueError(
                    f"OIDC_JWKS_URL is required in {self.environment}."
                )
        if self.environment == "production" and _looks_like_placeholder_secret(
            self.audit_hmac_secret
        ):
            raise ValueError("AUDIT_HMAC_SECRET must not be a placeholder in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
