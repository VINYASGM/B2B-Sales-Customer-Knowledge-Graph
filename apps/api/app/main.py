"""FastAPI application factory for the B2B Sales Customer Knowledge Graph API."""

from __future__ import annotations

from fastapi import FastAPI

from app.graph.contracts import AuditLogger, GraphRepository, TokenVerifier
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
) -> FastAPI:
    """Create and configure the FastAPI application with injectable P1/P2/P3 dependencies."""
    app = FastAPI(
        title="Customer Knowledge Graph API",
        version="0.1.0",
    )

    app.state.repo = repo or InMemoryGraphRepository()
    app.state.brief_workflow = brief_workflow or AccountBriefWorkflow()
    app.state.territory_workflow = territory_workflow or TerritoryQueryWorkflow()
    app.state.lead_discovery_workflow = lead_discovery_workflow or LeadDiscoveryWorkflow()
    app.state.token_verifier = token_verifier or LocalDevTokenVerifier()
    app.state.audit_logger = audit_logger or InMemoryAuditLogger()

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(accounts.router)
    app.include_router(territory.router)
    app.include_router(signals.router)
    app.include_router(stewardship.router)
    app.include_router(onboarding.router)
    app.include_router(mcp_router)
    return app


app = create_app()
