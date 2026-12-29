"""FastAPI application factory for the B2B Sales Customer Knowledge Graph API."""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

import httpx
import structlog
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.compliance.dpdp import (
    DPDPNoticeRegistry,
    ErasureWorkflow,
    GrievanceWorkflow,
    PostgresDPDPStore,
)
from app.compliance.suppression import PostgresSuppressionStore, UnifiedSuppressionStore
from app.core.auth import LocalOIDCDevStub
from app.core.config import get_settings
from app.core.observability import MetricsRegistry, configure_observability
from app.core.scim import PostgresSCIMStore, SCIMSyncService
from app.graph.contracts import AuditLogger, GraphRepository, TokenVerifier
from app.graph.postgres_repo import (
    OIDCTokenVerifierAdapter,
    PostgresAuditLogger,
    PostgresGraphRepository,
)
from app.graph.seed import InMemoryGraphRepository
from app.mcp import InMemoryAuditLogger, LocalDevTokenVerifier
from app.mcp import router as mcp_router
from app.routers import (
    accounts,
    compliance,
    graph,
    leads,
    onboarding,
    scim,
    signals,
    stewardship,
    territory,
)
from app.workflows.account_brief import AccountBriefWorkflow
from app.workflows.lead_discovery import LeadDiscoveryWorkflow
from app.workflows.llm_router import (
    InMemorySpendLedger,
    LlmRouter,
    PostgresSpendLedger,
    build_llm_router_from_settings,
)
from app.workflows.territory_query import TerritoryQueryWorkflow

HealthCheckFn = Callable[[], Awaitable[tuple[bool, str]]]

_SECURITY_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
    (b"strict-transport-security", b"max-age=63072000; includeSubDomains"),
)
_RATE_LIMIT_EXEMPT_PATHS = frozenset({"/health", "/ready", "/metrics"})


class _BodyTooLargeError(Exception):
    pass


class _SecurityMiddleware:
    """Pure-ASGI middleware adding security headers, body-size limits, and rate limiting."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_request_bytes: int,
        rate_limit_per_minute: int,
        metrics: MetricsRegistry,
    ) -> None:
        self.app = app
        self.max_request_bytes = max_request_bytes
        self.rate_limit_per_minute = rate_limit_per_minute
        self.metrics = metrics
        self._requests: dict[str, deque[float]] = defaultdict(deque)

    async def _send_json(
        self,
        send: Send,
        status_code: int,
        payload: dict[str, Any],
        extra_headers: tuple[tuple[bytes, bytes], ...] = (),
        request_id: str = "",
    ) -> None:
        body = json.dumps(payload).encode("utf-8")
        headers: list[tuple[bytes, bytes]] = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
            *_SECURITY_HEADERS,
            *extra_headers,
        ]
        if request_id:
            headers.append((b"x-request-id", request_id.encode("ascii")))
        await send({"type": "http.response.start", "status": status_code, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    def _is_rate_limited(self, client_key: str) -> int | None:
        now = time.monotonic()
        cutoff = now - 60.0
        bucket = self._requests[client_key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.rate_limit_per_minute:
            retry_after = max(1, int(60.0 - (now - bucket[0])) + 1)
            return retry_after
        bucket.append(now)
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "GET")
        raw_headers = scope.get("headers", ())
        req_id_raw = next(
            (v for k, v in raw_headers if k.lower() == b"x-request-id"),
            None,
        )
        request_id = req_id_raw.decode("ascii", errors="ignore").strip() if req_id_raw else ""
        if not request_id:
            request_id = uuid4().hex

        started = time.perf_counter()
        status_code = 500
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        content_length_raw = next(
            (v for k, v in raw_headers if k.lower() == b"content-length"),
            None,
        )
        if content_length_raw is not None:
            try:
                content_length = int(content_length_raw.decode("ascii"))
            except ValueError:
                status_code = 400
                await self._send_json(
                    send, 400, {"detail": "Invalid Content-Length header."}, request_id=request_id
                )
                return
            if content_length > self.max_request_bytes:
                status_code = 413
                await self._send_json(
                    send,
                    413,
                    {"detail": f"Payload exceeds maximum allowed size of {self.max_request_bytes} bytes."},
                    request_id=request_id,
                )
                return

        if path not in _RATE_LIMIT_EXEMPT_PATHS:
            client = scope.get("client")
            client_key = client[0] if client else "unknown"
            retry_after = self._is_rate_limited(client_key)
            if retry_after is not None:
                status_code = 429
                await self._send_json(
                    send,
                    429,
                    {"detail": "Rate limit exceeded. Retry later."},
                    extra_headers=((b"retry-after", str(retry_after).encode("ascii")),),
                    request_id=request_id,
                )
                return

        bytes_received = 0
        response_started = False

        async def bounded_receive() -> Message:
            nonlocal bytes_received
            message = await receive()
            if message["type"] == "http.request":
                chunk = message.get("body", b"")
                bytes_received += len(chunk)
                if bytes_received > self.max_request_bytes:
                    raise _BodyTooLargeError()
            return message

        async def secured_send(message: Message) -> None:
            nonlocal response_started, status_code
            if message["type"] == "http.response.start":
                response_started = True
                status_code = int(message.get("status", 200))
                headers = list(message.get("headers", ()))
                existing = {k.lower() for k, _ in headers}
                for key, val in _SECURITY_HEADERS:
                    if key not in existing:
                        headers.append((key, val))
                if b"x-request-id" not in existing:
                    headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, bounded_receive, secured_send)
        except _BodyTooLargeError:
            status_code = 413
            if not response_started:
                await self._send_json(
                    send,
                    413,
                    {"detail": f"Payload exceeds maximum allowed size of {self.max_request_bytes} bytes."},
                    request_id=request_id,
                )
        finally:
            if path != "/metrics":
                self.metrics.record_http_request(method, path, status_code, time.perf_counter() - started)
            structlog.contextvars.clear_contextvars()


def _format_component(ok: bool, detail: str) -> dict[str, str]:
    if ok:
        return {"status": "ok"}
    return {"status": "error", "error": detail}


def create_app(
    *,
    repo: GraphRepository | None = None,
    brief_workflow: AccountBriefWorkflow | None = None,
    territory_workflow: TerritoryQueryWorkflow | None = None,
    lead_discovery_workflow: LeadDiscoveryWorkflow | None = None,
    llm_router: LlmRouter | None = None,
    token_verifier: TokenVerifier | None = None,
    audit_logger: AuditLogger | None = None,
    storage_backend: str | None = None,
    require_auth: bool | None = None,
    db_health_check: HealthCheckFn | None = None,
    tei_health_check: HealthCheckFn | None = None,
    max_request_bytes: int | None = None,
    rate_limit_per_minute: int | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application with injectable P1/P2/P3 dependencies.

    When `storage_backend="postgres"` (or `CKG_STORAGE_BACKEND=postgres` / `ENVIRONMENT=production`),
    uses PostgreSQL 17 (`PostgresGraphRepository`), hash-chained `PostgresAuditLogger`, and
    `OIDCTokenVerifierAdapter` and fails loudly if Postgres is unreachable (no silent fallback).
    """
    settings = get_settings()
    backend = (
        storage_backend
        or os.getenv("CKG_STORAGE_BACKEND")
        or ("postgres" if settings.environment == "production" else "memory")
    ).lower()

    is_local_dev = settings.environment == "development" and backend == "memory"
    if require_auth is False and not is_local_dev:
        raise ValueError("require_auth=False is permitted only in development + memory mode.")

    if repo is None:
        if backend == "postgres":
            repo = PostgresGraphRepository(settings=settings)
        else:
            repo = InMemoryGraphRepository()

    if audit_logger is None:
        audit_logger = PostgresAuditLogger(settings=settings) if backend == "postgres" else InMemoryAuditLogger()

    auth_required = (not is_local_dev) or (token_verifier is not None) or bool(require_auth)

    if token_verifier is None:
        token_verifier = (
            OIDCTokenVerifierAdapter(settings=settings)
            if not is_local_dev
            else LocalDevTokenVerifier()
        )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            close_fn = getattr(repo, "close", None)
            if callable(close_fn):
                close_fn()

    app = FastAPI(
        title="Customer Knowledge Graph API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.state.storage_backend = backend
    app.state.auth_required = auth_required
    app.state.oidc_audience = settings.oidc_audience
    app.state.repo = repo
    app.state.embedding_client = getattr(repo, "_embedding_client", None)
    if backend == "postgres":
        engine = getattr(repo, "_sync_engine", None)
        app.state.suppression_store = (
            PostgresSuppressionStore(engine=engine)
            if engine is not None
            else PostgresSuppressionStore(database_url=settings.database_url)
        )
        app.state.dpdp_store = (
            PostgresDPDPStore(engine=engine)
            if engine is not None
            else PostgresDPDPStore(database_url=settings.database_url)
        )
        app.state.scim_store = (
            PostgresSCIMStore(engine=engine)
            if engine is not None
            else PostgresSCIMStore(database_url=settings.database_url)
        )
    else:
        app.state.suppression_store = UnifiedSuppressionStore()
        app.state.dpdp_store = None
        app.state.notice_registry = DPDPNoticeRegistry()
        app.state.grievance_workflow = GrievanceWorkflow()
        app.state.erasure_workflow = ErasureWorkflow()
        app.state.scim_store = SCIMSyncService()

    configure_observability()
    metrics = MetricsRegistry()
    app.state.metrics = metrics
    if backend == "postgres":
        engine = getattr(repo, "_sync_engine", None)
        spend_ledger = (
            PostgresSpendLedger(engine=engine)
            if engine is not None
            else PostgresSpendLedger(database_url=settings.database_url)
        )
        active_llm_router = llm_router or build_llm_router_from_settings(
            settings,
            spend_ledger=spend_ledger,
            on_spend=metrics.record_llm_spend,
        )
    else:
        spend_ledger = InMemorySpendLedger()
        active_llm_router = llm_router
    if active_llm_router is not None and active_llm_router._on_spend is None:
        active_llm_router._on_spend = metrics.record_llm_spend
    app.state.spend_ledger = spend_ledger
    app.state.llm_router = active_llm_router
    app.state.brief_workflow = brief_workflow or AccountBriefWorkflow(llm_router=active_llm_router)
    app.state.territory_workflow = territory_workflow or TerritoryQueryWorkflow(
        llm_router=active_llm_router
    )
    app.state.lead_discovery_workflow = lead_discovery_workflow or LeadDiscoveryWorkflow(
        suppression_store=app.state.suppression_store,
        on_bounce_gate_block=metrics.record_bounce_gate_block,
    )
    app.state.token_verifier = token_verifier
    app.state.audit_logger = audit_logger

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "storageBackend": backend}

    async def _default_db_check() -> tuple[bool, str]:
        if backend != "postgres":
            return True, "ok"
        engine = getattr(repo, "_sync_engine", None)
        if engine is None:
            return False, "postgres engine unavailable"

        def _ping() -> None:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))

        try:
            await asyncio.to_thread(_ping)
            return True, "ok"
        except Exception as exc:  # noqa: BLE001 — /ready converts probe errors to 503
            return False, str(exc)

    async def _default_tei_check() -> tuple[bool, str]:
        url = f"{settings.tei_base_url.rstrip('/')}/health"
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(url)
            if resp.status_code == 200:
                return True, "ok"
            return False, f"HTTP {resp.status_code}"
        except Exception as exc:  # noqa: BLE001 — /ready converts probe errors to 503
            return False, str(exc)

    active_db_check = db_health_check or _default_db_check
    active_tei_check = tei_health_check or _default_tei_check

    @app.get("/ready", tags=["health"])
    async def ready() -> JSONResponse:
        db_ok, db_detail = await active_db_check()
        tei_ok, tei_detail = await active_tei_check()
        all_ok = db_ok and tei_ok
        return JSONResponse(
            status_code=200 if all_ok else 503,
            content={
                "status": "ready" if all_ok else "not_ready",
                "storageBackend": backend,
                "components": {
                    "postgres": _format_component(db_ok, db_detail),
                    "tei": _format_component(tei_ok, tei_detail),
                },
            },
        )

    @app.get("/metrics", tags=["health"], include_in_schema=False)
    async def prometheus_metrics() -> PlainTextResponse:
        return PlainTextResponse(
            content=metrics.render_prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    app.add_middleware(
        _SecurityMiddleware,
        max_request_bytes=(
            max_request_bytes if max_request_bytes is not None else settings.max_request_bytes
        ),
        rate_limit_per_minute=(
            rate_limit_per_minute
            if rate_limit_per_minute is not None
            else settings.rate_limit_per_minute
        ),
        metrics=metrics,
    )

    @app.post("/api/auth/dev-token", tags=["auth"])
    async def issue_dev_token() -> dict[str, object]:
        if settings.environment == "production" or not settings.oidc_dev_stub_enabled:
            raise HTTPException(status_code=404, detail="Dev token endpoint is disabled.")
        stub = LocalOIDCDevStub(settings)
        token = stub.issue_token(
            user_id="demo-exec@thinkgraph.local",
            tenant_id="tenant-default",
            roles=["admin", "steward", "rep"],
            territories=["KA-BLR", "MH-27", "DL-NCR"],
            scopes=["ckg:read", "ckg:write", "ckg:steward", "ckg:admin"],
            expires_minutes=120,
        )
        return {"accessToken": token, "expiresIn": 7200, "tokenType": "Bearer"}

    app.include_router(accounts.router)
    app.include_router(graph.router)
    app.include_router(territory.router)
    app.include_router(leads.router)
    app.include_router(signals.router)
    app.include_router(stewardship.router)
    app.include_router(onboarding.router)
    app.include_router(compliance.router)
    app.include_router(scim.router)
    app.include_router(mcp_router)
    return app


app = create_app()
