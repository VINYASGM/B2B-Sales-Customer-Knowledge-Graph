"""Account hub REST + SSE brief streaming endpoints."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel, SemanticSearchHit
from app.graph.tei import EmbeddingDimensionError
from app.ingestion.customer_service import ingest_customer_content
from app.routers import (
    SSE_HEADERS,
    STEWARD_ROLES,
    format_sse_event,
    record_audit_event,
    require_rest_auth,
)
from app.workflows.account_brief import AccountBriefWorkflow

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


class CreateAccountRequest(CamelModel):
    name: str
    pan: str | None = None
    gstin: str | None = None
    cin: str | None = None
    industry: str = "B2B Manufacturing & Engineering"
    city: str = "Pune"
    region: str | None = None
    owner: str = "Unassigned"
    arr_inr_lakhs: float = 0.0
    email: str | None = None
    phone: str | None = None
    contact_name: str = "Primary Contact"
    contact_role: str = "Decision Maker"
    payment_terms: str | None = None
    source_system: str = "manual_entry"


class SemanticSearchRequest(CamelModel):
    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=10, ge=1, le=50)


class SemanticSearchResponse(CamelModel):
    query: str
    hits: list[SemanticSearchHit]


@router.post("/semantic-search")
async def semantic_search_accounts(
    body: SemanticSearchRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    try:
        hits = repo.semantic_search(body.query, auth, limit=body.limit)
    except ValueError as exc:
        record_audit_event(
            request,
            action="account.semantic_search",
            resource="assertions:semantic",
            outcome="error",
            metadata={"reason": "invalid_input"},
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid semantic search query or embedding payload.",
        ) from exc
    except (httpx.HTTPError, EmbeddingDimensionError, OSError) as exc:
        record_audit_event(
            request,
            action="account.semantic_search",
            resource="assertions:semantic",
            outcome="error",
            metadata={"reason": "tei_unavailable"},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Embedding service is currently unavailable.",
        ) from exc

    record_audit_event(
        request,
        action="account.semantic_search",
        resource="assertions:semantic",
        outcome="allowed",
        metadata={"hits": len(hits), "limit": body.limit},
    )
    return SemanticSearchResponse(query=body.query.strip(), hits=hits).model_dump(by_alias=True)


@router.get("")
async def list_accounts(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    accounts = repo.list_accounts(auth)
    return [a.model_dump(by_alias=True) for a in accounts]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_account(
    body: CreateAccountRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    summary = ingest_customer_content(
        repo=repo,
        auth=auth,
        content=json.dumps(body.model_dump(by_alias=False)),
        fmt="json",
        source_system=body.source_system,
        dry_run=False,
    )
    record_audit_event(
        request,
        action="account.create",
        resource=f"account:{body.name}",
        outcome="allowed" if summary.records_accepted > 0 else "error",
        metadata={"accepted": summary.records_accepted, "rejected": summary.records_rejected},
    )
    if summary.records_accepted == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Customer record rejected.",
                "errors": [e.model_dump(by_alias=True) for e in summary.errors],
            },
        )
    return summary.model_dump(by_alias=True)


@router.get("/{account_id}")
async def get_account(
    account_id: str,
    request: Request,
    as_of: str | None = Query(default=None),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    payload = account.model_dump(by_alias=True)
    if as_of is not None:
        cutoff = as_of[:10]
        payload["asOf"] = as_of
        payload["timeline"] = [ev for ev in payload.get("timeline", []) if str(ev.get("date", ""))[:10] <= cutoff]
        payload["claims"] = [
            cl for cl in payload.get("claims", []) if str(cl.get("lastVerifiedAt", ""))[:10] <= cutoff
        ]
    return payload


@router.get("/{account_id}/stream")
async def stream_account_brief(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> StreamingResponse:
    repo = request.app.state.repo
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
