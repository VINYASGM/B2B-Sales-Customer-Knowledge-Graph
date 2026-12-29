"""Stage 3A unit tests for persistent audit event retrieval (mocked Postgres + in-memory)."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.graph.contracts import AuditEvent, AuthContext, TokenVerifier
from app.graph.postgres_repo import PostgresAuditLogger
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.mcp.auth import InMemoryAuditLogger


class _TenantTokenVerifier(TokenVerifier):
    def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
        tenant_id = "tenant-beta" if token == "token-beta" else "tenant-alpha"
        return AuthContext(
            subject_id=f"user-{tenant_id}",
            tenant_id=tenant_id,
            scopes=["ckg:read", "ckg:steward"],
            is_admin=True,
            allow_unrestricted_territories=True,
        )


def _make_fake_session_factory(rows: list[dict[str, object]]):
    """Create a mocked async_sessionmaker returning rows filtered by tenant_id/limit/offset."""
    captured_params: list[dict[str, object]] = []

    async def _execute(stmt, params=None):
        sql = str(stmt)
        res = MagicMock()
        if "SELECT row_hash" in sql:
            res.scalar_one_or_none.return_value = None
            return res
        if "INSERT INTO security_audit_logs" in sql:
            assert params is not None
            rows.append(
                {
                    "audit_id": params["audit_id"],
                    "tenant_id": params["tenant_id"],
                    "actor_pseudonym": params["actor_pseudonym"],
                    "action": params["action"],
                    "resource_type": params["resource_type"],
                    "outcome": params["outcome"],
                    "metadata": params["metadata"],
                    "created_at": params["created_at"],
                }
            )
            return res
        if "FROM security_audit_logs" in sql:
            assert params is not None
            captured_params.append(dict(params))
            tenant_id = params["tenant_id"]
            offset = int(params["offset"])
            limit = int(params["limit"])
            filtered = [r for r in reversed(rows) if r["tenant_id"] == tenant_id]
            res.mappings.return_value.all.return_value = filtered[offset : offset + limit]
            return res
        return res

    session = MagicMock()
    session.execute = AsyncMock(side_effect=_execute)
    session.begin = MagicMock(return_value=AsyncMock(__aenter__=AsyncMock(return_value=None), __aexit__=AsyncMock(return_value=None)))

    factory = MagicMock(
        return_value=AsyncMock(__aenter__=AsyncMock(return_value=session), __aexit__=AsyncMock(return_value=None))
    )
    return factory, captured_params


def test_postgres_audit_logger_write_then_read_mocked() -> None:
    rows: list[dict[str, object]] = []
    factory, captured_params = _make_fake_session_factory(rows)

    with (
        patch("app.graph.postgres_repo.build_async_engine", return_value=MagicMock()),
        patch("app.graph.postgres_repo.build_session_factory", return_value=factory),
        patch("app.graph.postgres_repo.apply_rls_context", new=AsyncMock()),
    ):
        logger = PostgresAuditLogger()
        logger.record(
            AuditEvent(
                event_id="aud-1",
                tenant_id="tenant-alpha",
                actor_subject_id="user-1",
                action="stewardship.flag.create",
                resource="flag:1",
                outcome="allowed",
                timestamp=datetime.now(UTC).isoformat(),
                metadata={"accountId": "acc-1"},
            )
        )
        events = logger.list_events("tenant-alpha", limit=10, offset=0)

    assert len(events) == 1
    assert events[0].tenant_id == "tenant-alpha"
    assert events[0].action == "stewardship.flag.create"
    assert events[0].resource == "flag:1"
    assert events[0].outcome == "allowed"
    assert events[0].metadata == {"accountId": "acc-1"}
    assert captured_params[-1] == {"tenant_id": "tenant-alpha", "limit": 10, "offset": 0}


def test_postgres_audit_logger_tenant_isolation_and_empty_history_mocked() -> None:
    rows: list[dict[str, object]] = []
    factory, _ = _make_fake_session_factory(rows)

    with (
        patch("app.graph.postgres_repo.build_async_engine", return_value=MagicMock()),
        patch("app.graph.postgres_repo.build_session_factory", return_value=factory),
        patch("app.graph.postgres_repo.apply_rls_context", new=AsyncMock()),
    ):
        logger = PostgresAuditLogger()
        assert logger.list_events("tenant-empty") == []

        logger.record(
            AuditEvent(
                event_id="aud-a",
                tenant_id="tenant-alpha",
                actor_subject_id="user-a",
                action="account.read",
                resource="account:1",
                outcome="allowed",
                timestamp=datetime.now(UTC).isoformat(),
            )
        )
        logger.record(
            AuditEvent(
                event_id="aud-b",
                tenant_id="tenant-beta",
                actor_subject_id="user-b",
                action="account.read",
                resource="account:2",
                outcome="allowed",
                timestamp=datetime.now(UTC).isoformat(),
            )
        )

        alpha_events = logger.list_events("tenant-alpha")
        beta_events = logger.list_events("tenant-beta")

    assert [e.tenant_id for e in alpha_events] == ["tenant-alpha"]
    assert [e.tenant_id for e in beta_events] == ["tenant-beta"]


def test_stewardship_audit_endpoint_pagination_and_tenant_isolation_in_memory() -> None:
    logger = InMemoryAuditLogger()
    for idx in range(5):
        logger.record(
            AuditEvent(
                event_id=f"aud-a-{idx}",
                tenant_id="tenant-alpha",
                actor_subject_id="user-a",
                action=f"action.{idx}",
                resource=f"res:{idx}",
                outcome="allowed",
                timestamp=f"2026-01-01T00:00:0{idx}+00:00",
            )
        )
    logger.record(
        AuditEvent(
            event_id="aud-b-0",
            tenant_id="tenant-beta",
            actor_subject_id="user-b",
            action="beta.action",
            resource="res:beta",
            outcome="allowed",
            timestamp="2026-01-01T00:00:09+00:00",
        )
    )

    app = create_app(
        repo=InMemoryGraphRepository(),
        audit_logger=logger,
        token_verifier=_TenantTokenVerifier(),
        storage_backend="memory",
        require_auth=True,
    )
    client = TestClient(app)

    resp = client.get(
        "/api/stewardship/audit?limit=2&offset=1",
        headers={"Authorization": "Bearer token-alpha"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert [item["eventId"] for item in data] == ["aud-a-3", "aud-a-2"]
    assert all(item["tenantId"] == "tenant-alpha" for item in data)

    empty_resp = client.get(
        "/api/stewardship/audit?limit=10&offset=10",
        headers={"Authorization": "Bearer token-beta"},
    )
    assert empty_resp.status_code == 200
    assert empty_resp.json() == []
