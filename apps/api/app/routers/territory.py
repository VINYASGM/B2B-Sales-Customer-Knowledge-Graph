"""Territory query studio REST + SSE endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.graph.contracts import CamelModel, TerritoryChip
from app.routers import SSE_HEADERS, format_sse_event, get_request_auth
from app.workflows.territory_query import TerritoryQueryWorkflow

router = APIRouter(prefix="/api/territory", tags=["territory"])


class TerritoryQueryRequest(CamelModel):
    query: str = Field(default="")
    chips: list[TerritoryChip] | None = None
    hops: Literal[1, 2] = 2


@router.post("/query")
async def query_territory(body: TerritoryQueryRequest, request: Request) -> dict[str, object]:
    repo = request.app.state.repo
    workflow: TerritoryQueryWorkflow = request.app.state.territory_workflow
    accounts = repo.list_accounts(get_request_auth(request))
    result = await workflow.execute(accounts=accounts, query=body.query, chips=body.chips, hops=body.hops)
    return result.model_dump(by_alias=True)


@router.post("/query/stream")
async def stream_territory_query(body: TerritoryQueryRequest, request: Request) -> StreamingResponse:
    repo = request.app.state.repo
    workflow: TerritoryQueryWorkflow = request.app.state.territory_workflow
    accounts = repo.list_accounts(get_request_auth(request))

    async def event_gen() -> AsyncIterator[str]:
        async for event_name, payload in workflow.stream_events(
            accounts=accounts,
            query=body.query,
            chips=body.chips,
            hops=body.hops,
        ):
            yield format_sse_event(event_name, payload)

    return StreamingResponse(event_gen(), media_type="text/event-stream", headers=SSE_HEADERS)
