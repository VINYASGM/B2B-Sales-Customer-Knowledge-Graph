"""FastAPI REST and SSE routers matching the apps/web contract."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from fastapi import HTTPException, Request, status

from app.graph.contracts import AuditEvent, AuthContext, TokenVerifier
from app.mcp.auth import InsufficientScopeError, InvalidTokenError

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}

_BEARER_CHALLENGE = 'Bearer resource_metadata="/.well-known/oauth-protected-resource"'
STEWARD_ROLES: tuple[str, ...] = ("admin", "steward")
DRAFT_APPROVER_ROLES: tuple[str, ...] = ("admin", "steward", "manager", "rep")


def _enforce_roles(auth: AuthContext, required_roles: tuple[str, ...]) -> None:
    if not required_roles:
        return
    if auth.roles:
        allowed = any(role in required_roles for role in auth.roles)
    else:
        allowed = auth.is_admin
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient role; requires one of: {', '.join(required_roles)}.",
        )


def _extract_bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header:
        return None
    parts = header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed Authorization header; expected Bearer token.",
            headers={"WWW-Authenticate": _BEARER_CHALLENGE},
        )
    token = parts[1].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Empty Bearer token.",
            headers={"WWW-Authenticate": _BEARER_CHALLENGE},
        )
    return token


def _verify_request_token(request: Request, token: str, required_scope: str) -> AuthContext:
    verifier: TokenVerifier | None = getattr(request.app.state, "token_verifier", None)
    if verifier is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verifier not configured.",
            headers={"WWW-Authenticate": _BEARER_CHALLENGE},
        )
    audience: str = getattr(request.app.state, "oidc_audience", "ckg-api")
    try:
        return verifier.verify_bearer(token, audience, required_scope)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc) or "Invalid bearer token.",
            headers={"WWW-Authenticate": _BEARER_CHALLENGE},
        ) from exc
    except InsufficientScopeError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc) or f"Missing required scope: {required_scope}",
        ) from exc


def require_rest_auth(
    required_scope: str = "ckg:read",
    *,
    required_roles: tuple[str, ...] = (),
) -> Callable[[Request], AuthContext]:
    """FastAPI dependency enforcing bearer-token auth in production/Postgres/verifier modes.

    In explicit local development (`auth_required=False`), allows unauthenticated standalone
    requests with the local dev context, while still verifying any provided Bearer token.
    """

    def _dependency(request: Request) -> AuthContext:
        auth_required = bool(getattr(request.app.state, "auth_required", False))
        token = _extract_bearer_token(request)
        if token is not None:
            auth = _verify_request_token(request, token, required_scope)
            _enforce_roles(auth, required_roles)
            request.state.auth = auth
            return auth

        if auth_required:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Bearer token.",
                headers={"WWW-Authenticate": _BEARER_CHALLENGE},
            )

        existing = getattr(request.state, "auth", None)
        if existing is not None:
            return existing

        dev_auth = AuthContext(
            subject_id="demo-user",
            tenant_id="tenant-demo",
            roles=["admin"],
            scopes=["ckg:read", "ckg:steward", "ckg:draft:approve"],
            is_admin=True,
            allow_unrestricted_territories=True,
        )
        request.state.auth = dev_auth
        return dev_auth

    return _dependency


def get_request_auth(request: Request) -> AuthContext:
    """Return middleware/dependency-attached AuthContext; fail closed when auth is required."""
    existing = getattr(request.state, "auth", None)
    if existing is not None:
        return existing
    if getattr(request.app.state, "auth_required", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": _BEARER_CHALLENGE},
        )
    return AuthContext(
        subject_id="demo-user",
        tenant_id="tenant-demo",
        roles=["admin"],
        scopes=["ckg:read", "ckg:steward", "ckg:draft:approve"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )


def record_audit_event(
    request: Request,
    *,
    action: str,
    resource: str,
    outcome: Literal["allowed", "denied", "error"] = "allowed",
    metadata: dict[str, str | int | bool | None] | None = None,
) -> None:
    """Record a tenant-scoped audit event via app.state.audit_logger if configured."""
    logger = getattr(request.app.state, "audit_logger", None)
    if logger is None:
        return
    auth = get_request_auth(request)
    logger.record(
        AuditEvent(
            event_id=f"aud-{uuid4().hex[:10]}",
            tenant_id=auth.tenant_id,
            actor_subject_id=auth.subject_id,
            action=action,
            resource=resource,
            outcome=outcome,
            timestamp=datetime.now(timezone.utc).isoformat(),
            metadata=metadata or {},
        )
    )


def format_sse_event(event: str, data: dict[str, Any]) -> str:
    """Format a single Server-Sent Event frame."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
