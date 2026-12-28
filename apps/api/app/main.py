"""FastAPI application factory for the B2B Sales Customer Knowledge Graph API."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.core.auth import LocalOIDCDevStub
from app.core.config import get_settings
from app.graph.contracts import AuditLogger, GraphRepository, TokenVerifier
from app.graph.postgres_repo import (
    OIDCTokenVerifierAdapter,
    PostgresAuditLogger,
    PostgresGraphRepository,
)
from app.graph.seed import InMemoryGraphRepository
from app.mcp import InMemoryAuditLogger, LocalDevTokenVerifier
from app.mcp import router as mcp_router
from app.routers import accounts, onboarding, signals, stewardship, territory
from app.workflows.account_brief import AccountBriefWorkflow
from app.workflows.lead_discovery import LeadDiscoveryWorkflow
from app.workflows.territory_query import TerritoryQueryWorkflow


def create_app(
    *,
    repo: GraphRepository | None = None,
    brief_workflow: AccountBriefWorkflow | None = None,
    territory_workflow: TerritoryQueryWorkflow | None = None,
    lead_discovery_workflow: LeadDiscoveryWorkflow | None = None,
    token_verifier: TokenVerifier | None = None,
    audit_logger: AuditLogger | None = None,
    storage_backend: str | None = None,
    require_auth: bool | None = None,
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
            if hasattr(repo, "close"):
                repo.close()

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
    app.state.brief_workflow = brief_workflow or AccountBriefWorkflow()
    app.state.territory_workflow = territory_workflow or TerritoryQueryWorkflow()
    app.state.lead_discovery_workflow = lead_discovery_workflow or LeadDiscoveryWorkflow()
    app.state.token_verifier = token_verifier
    app.state.audit_logger = audit_logger

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "storageBackend": backend}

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
    app.include_router(territory.router)
    app.include_router(signals.router)
    app.include_router(stewardship.router)
    app.include_router(onboarding.router)
    app.include_router(mcp_router)
    return app


app = create_app()
