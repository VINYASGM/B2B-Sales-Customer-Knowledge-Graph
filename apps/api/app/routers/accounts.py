"""Account hub REST + SSE brief streaming endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from app.routers import SSE_HEADERS, format_sse_event, get_request_auth
from app.workflows.account_brief import AccountBriefWorkflow

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


@router.get("")
async def list_accounts(request: Request) -> list[dict[str, object]]:
    repo = request.app.state.repo
    accounts = repo.list_accounts(get_request_auth(request))
    return [a.model_dump(by_alias=True) for a in accounts]


@router.get("/{account_id}")
async def get_account(
    account_id: str,
    request: Request,
    as_of: str | None = Query(default=None),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account(account_id, get_request_auth(request))
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    payload = account.model_dump(by_alias=True)
    if as_of is not None:
        payload["asOf"] = as_of
    return payload


@router.get("/{account_id}/stream")
async def stream_account_brief(account_id: str, request: Request) -> StreamingResponse:
    repo = request.app.state.repo
    auth = get_request_auth(request)
    account = repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")

    workflow: AccountBriefWorkflow = request.app.state.brief_workflow

    async def event_gen() -> AsyncIterator[str]:
        brief = await workflow.build_brief(
            account=account,
            auth=auth,
            raw_text_hits=[ev.summary for ev in account.timeline[:3]],
            cached_public_snapshot="Cached statutory status available",
        )
        yield format_sse_event("brief", brief.model_dump(by_alias=True))
        yield format_sse_event("done", {"ok": True})

    return StreamingResponse(event_gen(), media_type="text/event-stream", headers=SSE_HEADERS)
