"""OIDC / OAuth 2.1 Resource Server (RFC 9728, RFC 8707), Local OIDC Stub, and RBAC/ABAC Policy."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from urllib.parse import urlparse

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.db import RLSContext

RoleType = Literal["admin", "steward", "manager", "rep", "viewer"]
_KNOWN_ROLES = frozenset({"admin", "steward", "manager", "rep", "viewer"})

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticatedPrincipal(BaseModel):
    """Verified OIDC / OAuth 2.1 principal for pre-retrieval RLS and policy checks."""

    user_id: str
    tenant_id: str
    roles: tuple[RoleType, ...] = ("rep",)
    territories: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ("ckg:read",)
    delegated_client_id: str | None = None
    auth_method: Literal["jwks", "oidc_dev_stub"] = "jwks"

    def to_rls_context(self) -> RLSContext:
        bypass_territory = any(r in {"admin", "steward"} for r in self.roles)
        return RLSContext(
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            territories=self.territories,
            bypass_territory_scope=bypass_territory,
        )


def build_protected_resource_metadata(settings: Settings | None = None) -> dict[str, Any]:
    """Return RFC 9728 OAuth 2.0 Protected Resource Metadata document."""
    cfg = settings or get_settings()
    origin = cfg.public_origin.rstrip("/")
    return {
        "resource": f"{origin}/mcp",
        "authorization_servers": [cfg.oidc_issuer],
        "scopes_supported": [
            "ckg:read",
            "ckg:draft:approve",
            "ckg:steward",
            "ckg:erasure",
            "ckg:scim",
            "mcp:tools:read",
        ],
        "bearer_methods_supported": ["header"],
        "resource_documentation": f"{origin}/docs",
    }


class LocalOIDCDevStub:
    """Air-gapped local OIDC token issuer/verifier for development and unit tests."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def issue_token(
        self,
        *,
        user_id: str,
        tenant_id: str,
        roles: list[RoleType] | None = None,
        territories: list[str] | None = None,
        scopes: list[str] | None = None,
        audience: str | None = None,
        expires_minutes: int = 60,
        client_id: str | None = None,
    ) -> str:
        if not self._settings.oidc_dev_stub_enabled:
            raise PermissionError("Local OIDC dev stub is disabled.")

        now = datetime.now(timezone.utc)
        payload: dict[str, Any] = {
            "iss": self._settings.oidc_issuer,
            "sub": user_id,
            "tenant_id": tenant_id,
            "aud": audience or self._settings.oidc_audience,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
            "roles": roles or ["rep"],
            "territories": territories or [],
            "scope": " ".join(scopes or ["ckg:read"]),
        }
        if client_id:
            payload["azp"] = client_id
        return jwt.encode(payload, self._settings.oidc_dev_stub_secret, algorithm="HS256")

    def verify_token(self, token: str, expected_audience: str | None = None) -> AuthenticatedPrincipal:
        if not self._settings.oidc_dev_stub_enabled:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Local OIDC dev stub is disabled.",
            )
        aud = expected_audience or self._settings.oidc_audience
        try:
            claims = jwt.decode(
                token,
                self._settings.oidc_dev_stub_secret,
                algorithms=["HS256"],
                audience=aud,
                issuer=self._settings.oidc_issuer,
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid bearer token: {exc}",
            ) from exc

        return _claims_to_principal(claims, auth_method="oidc_dev_stub")


_TRUSTED_AIRGAPPED_JWKS_HOSTS = frozenset({"keycloak", "localhost", "127.0.0.1", "::1"})
_TRUSTED_INTERNAL_JWKS_HOSTS = frozenset({"keycloak"})
_LOCALHOST_DEV_JWKS_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def validate_jwks_url(url: str, *, airgapped_mode: bool = True) -> str:
    """Validate OIDC JWKS URL: local-only in airgapped mode; HTTPS, localhost, or bundled keycloak otherwise."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Invalid OIDC JWKS URL: {url!r}")
    if parsed.username or parsed.password:
        raise ValueError("OIDC JWKS URL must not contain embedded credentials.")
    host = parsed.hostname.lower()
    if airgapped_mode:
        if host not in _TRUSTED_AIRGAPPED_JWKS_HOSTS:
            raise ValueError(
                f"External OIDC JWKS host {host!r} rejected while AIRGAPPED_MODE=true."
            )
        return cleaned
    if (
        parsed.scheme == "http"
        and host not in _LOCALHOST_DEV_JWKS_HOSTS
        and host not in _TRUSTED_INTERNAL_JWKS_HOSTS
    ):
        raise ValueError(f"Insecure HTTP OIDC JWKS host {host!r} rejected.")
    return cleaned


class OIDCResourceServer:
    """OIDC / OAuth 2.1 Resource Server with JWKS verification and RFC 8707 audience checks."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        if self._settings.oidc_jwks_url:
            validated_url = validate_jwks_url(
                self._settings.oidc_jwks_url,
                airgapped_mode=self._settings.airgapped_mode,
            )
            self._jwk_client: PyJWKClient | None = PyJWKClient(validated_url)
        else:
            self._jwk_client = None
        if self._jwk_client is None and not self._settings.oidc_dev_stub_enabled:
            raise ValueError(
                "OIDC_JWKS_URL is required unless the development OIDC dev stub is explicitly enabled."
            )
        self._dev_stub: LocalOIDCDevStub | None = (
            LocalOIDCDevStub(self._settings) if self._settings.oidc_dev_stub_enabled else None
        )

    def verify_bearer(
        self,
        token: str,
        *,
        required_scopes: tuple[str, ...] = (),
        expected_resource_audience: str | None = None,
    ) -> AuthenticatedPrincipal:
        aud = expected_resource_audience or self._settings.oidc_audience

        if self._jwk_client is not None:
            try:
                signing_key = self._jwk_client.get_signing_key_from_jwt(token)
                claims = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=["RS256", "ES256"],
                    audience=aud,
                    issuer=self._settings.oidc_issuer,
                )
                principal = _claims_to_principal(claims, auth_method="jwks")
            except jwt.PyJWTError as exc:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"JWKS token verification failed: {exc}",
                ) from exc
        elif self._dev_stub is not None:
            principal = self._dev_stub.verify_token(token, expected_audience=aud)
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OIDC verifier is not configured.",
            )

        missing = [s for s in required_scopes if s not in principal.scopes]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required OAuth scopes: {', '.join(missing)}",
            )
        return principal


def _claims_to_principal(
    claims: dict[str, Any],
    *,
    auth_method: Literal["jwks", "oidc_dev_stub"],
) -> AuthenticatedPrincipal:
    tenant_id = str(claims.get("tenant_id") or "").strip()
    user_id = str(claims.get("sub") or "").strip()
    if not tenant_id or not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing required 'sub' or 'tenant_id' claim.",
        )

    raw_scope = claims.get("scope", "")
    scopes = tuple(s for s in str(raw_scope).split() if s)
    raw_roles = claims.get("roles")
    if raw_roles is None:
        roles: tuple[RoleType, ...] = ("viewer",)
    else:
        if isinstance(raw_roles, str):
            role_values: list[Any] = [raw_roles]
        elif isinstance(raw_roles, list):
            role_values = raw_roles
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token 'roles' claim must be a string or array.",
            )
        if not all(isinstance(role, str) for role in role_values):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token 'roles' claim must contain only strings.",
            )
        valid_roles = tuple(role for role in role_values if role in _KNOWN_ROLES)
        roles = valid_roles or ("viewer",)  # type: ignore[assignment]
    raw_territories = claims.get("territories") or []

    return AuthenticatedPrincipal(
        user_id=user_id,
        tenant_id=tenant_id,
        roles=roles,
        territories=tuple(str(t) for t in raw_territories),
        scopes=scopes,
        delegated_client_id=claims.get("azp"),
        auth_method=auth_method,
    )


class PolicyEvaluator:
    """Deterministic RBAC/ABAC + Segregation of Duties + Field-Level PII/Pricing Masking."""

    @staticmethod
    def can_author_matching_rules(principal: AuthenticatedPrincipal) -> bool:
        return "admin" in principal.roles

    @staticmethod
    def can_adjudicate_merge_split(principal: AuthenticatedPrincipal) -> bool:
        # Segregation of duties: stewards approve merges/splits, separate from rule authoring
        return "steward" in principal.roles

    @staticmethod
    def can_publish_crm_writeback(principal: AuthenticatedPrincipal) -> bool:
        return any(r in {"manager", "rep"} for r in principal.roles) and "ckg:writeback" in principal.scopes

    @staticmethod
    def mask_sensitive_fields(
        record: dict[str, Any],
        principal: AuthenticatedPrincipal,
    ) -> dict[str, Any]:
        """Mask raw personal contact details & unit pricing for viewer-only principals."""
        masked = dict(record)
        if "viewer" in principal.roles and len(principal.roles) == 1:
            for field_name in ("primary_email", "primary_phone", "unit_price", "margin_pct"):
                if field_name in masked and masked[field_name] is not None:
                    masked[field_name] = "[MASKED]"
        return masked


def get_current_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedPrincipal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        origin = settings.public_origin.rstrip("/")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token.",
            headers={
                "WWW-Authenticate": (
                    f'Bearer resource_metadata="{origin}/.well-known/oauth-protected-resource"'
                )
            },
        )
    server = OIDCResourceServer(settings)
    return server.verify_bearer(credentials.credentials)


def require_scopes(*required_scopes: str):
    """FastAPI dependency factory enforcing RFC 8707 / OAuth 2.1 scopes."""

    def _dependency(
        principal: AuthenticatedPrincipal = Depends(get_current_principal),
    ) -> AuthenticatedPrincipal:
        missing = [s for s in required_scopes if s not in principal.scopes]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient scope; missing: {', '.join(missing)}",
            )
        return principal

    return _dependency
