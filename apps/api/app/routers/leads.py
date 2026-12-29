"""Public-record never-ordered lookalike lead discovery router."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.graph.contracts import AuthContext
from app.routers import record_audit_event, require_rest_auth
from app.workflows.lead_discovery import discover_public_lookalikes

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.get("/discover")
async def discover_public_leads(
    request: Request,
    top_k: int = Query(default=10, ge=1, le=50),
    industry: str | None = Query(default=None),
    pin_prefix: str | None = Query(default=None),
    min_similarity: float = Query(default=0.15, ge=0.0, le=1.0),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    accounts = repo.list_accounts(auth)
    prospects = repo.list_prospects(auth)
    result = discover_public_lookalikes(
        accounts,
        prospects,
        top_k=top_k,
        industry=industry,
        pin_prefix=pin_prefix,
        min_similarity=min_similarity,
    )
    record_audit_event(
        request,
        action="leads.discover_public",
        resource="leads:discover",
        metadata={
            "leadCount": len(result.leads),
            "excludedCount": result.excluded_existing_or_ordered,
        },
    )
    return result.model_dump(by_alias=True)
