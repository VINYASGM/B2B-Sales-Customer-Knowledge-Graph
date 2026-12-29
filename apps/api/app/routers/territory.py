"""Territory query studio REST + SSE endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel, TerritoryChip
from app.routers import SSE_HEADERS, format_sse_event, record_audit_event, require_rest_auth
from app.workflows.territory_query import TerritoryQueryWorkflow, TerritoryStructuredFilters
from app.workflows.territory_simulator import simulate_territory_plan

router = APIRouter(prefix="/api/territory", tags=["territory"])


class TerritoryQueryRequest(CamelModel):
    query: str = Field(default="")
    chips: list[TerritoryChip] | None = None
    filters: TerritoryStructuredFilters | None = None
    hops: Literal[1, 2] = 2


class TerritorySimulationRequest(CamelModel):
    reassignments: dict[str, str] = Field(default_factory=dict)
    exclude_industries: list[str] = Field(default_factory=list)
    rep_account_ceiling: int = Field(default=25, ge=1)
    rep_quota_inr_lakhs: float | None = Field(default=None, ge=0.0)


@router.post("/query")
async def query_territory(
    body: TerritoryQueryRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    workflow: TerritoryQueryWorkflow = request.app.state.territory_workflow
    accounts = repo.list_accounts(auth)
    result = await workflow.execute(
        accounts=accounts,
        query=body.query,
        chips=body.chips,
        filters=body.filters,
        hops=body.hops,
    )
    return result.model_dump(by_alias=True)


@router.post("/query/stream")
async def stream_territory_query(
    body: TerritoryQueryRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> StreamingResponse:
    repo = request.app.state.repo
    workflow: TerritoryQueryWorkflow = request.app.state.territory_workflow
    accounts = repo.list_accounts(auth)

    async def event_gen() -> AsyncIterator[str]:
        async for event_name, payload in workflow.stream_events(
            accounts=accounts,
            query=body.query,
            chips=body.chips,
            hops=body.hops,
        ):
            yield format_sse_event(event_name, payload)

    return StreamingResponse(event_gen(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("/simulate")
async def simulate_territory(
    body: TerritorySimulationRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    accounts = request.app.state.repo.list_accounts(auth)
    result = simulate_territory_plan(
        accounts,
        reassignments=body.reassignments,
        exclude_industries=body.exclude_industries,
        rep_account_ceiling=body.rep_account_ceiling,
        rep_quota_inr_lakhs=body.rep_quota_inr_lakhs,
    )
    record_audit_event(
        request,
        action="territory.simulate",
        resource="territory:simulation",
        metadata={
            "reassigned": result.reassigned_count,
            "excluded": result.excluded_count,
        },
    )
    return result.model_dump(by_alias=True)
