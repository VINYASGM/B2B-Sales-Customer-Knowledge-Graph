"""Territory query studio REST + SSE endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel, TerritoryChip
from app.routers import SSE_HEADERS, format_sse_event, require_rest_auth
from app.workflows.territory_query import TerritoryQueryWorkflow

router = APIRouter(prefix="/api/territory", tags=["territory"])


class TerritoryQueryRequest(CamelModel):
    query: str = Field(default="")
    chips: list[TerritoryChip] | None = None
    hops: Literal[1, 2] = 2


@router.post("/query")
async def query_territory(
    body: TerritoryQueryRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    workflow: TerritoryQueryWorkflow = request.app.state.territory_workflow
    accounts = repo.list_accounts(auth)
    result = await workflow.execute(accounts=accounts, query=body.query, chips=body.chips, hops=body.hops)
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
