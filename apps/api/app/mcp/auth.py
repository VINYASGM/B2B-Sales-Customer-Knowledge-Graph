"""OAuth 2.1 delegated bearer verifier port and pseudonymous security_audit_logs sink."""

from __future__ import annotations

from app.graph.contracts import AuditEvent, AuthContext


class InvalidTokenError(PermissionError):
    """Raised when an OAuth 2.1 bearer token is missing or invalid (HTTP 401)."""


class InsufficientScopeError(PermissionError):
    """Raised when RFC 8707 audience or scope requirements are not met (HTTP 403)."""


class LocalDevTokenVerifier:
    """Fail-closed default stub verifier until P1 wires production JWKS / OIDC verification."""

    def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
        if not token or token != "dev-local-token":
            raise InvalidTokenError("Invalid bearer token")
        return AuthContext(
            subject_id="sub-dev-local",
            tenant_id="tenant-demo",
            territories=[],
            roles=["rep"],
            scopes=[required_scope],
            is_admin=False,
            allow_unrestricted_territories=True,
        )


class InMemoryAuditLogger:
    """In-memory pseudonymous audit recorder used until P1 Postgres security_audit_logs lands."""

    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)

    def list_events(self, tenant_id: str, *, limit: int = 100, offset: int = 0) -> list[AuditEvent]:
        tenant_events = [e for e in reversed(self.events) if e.tenant_id == tenant_id]
        return tenant_events[offset : offset + limit]
