"""Stewardship possible-match adjudication and Flag-and-Log endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, status

from app.graph.contracts import CamelModel, FlaggedIssue
from app.routers import get_request_auth

router = APIRouter(prefix="/api/stewardship", tags=["stewardship"])


class AdjudicateRequest(CamelModel):
    decision: Literal["merged", "split"]


class CreateFlagRequest(CamelModel):
    account_id: str
    account_name: str
    claim_label: str
    note: str
    reported_by: str


@router.get("/matches")
async def list_matches(request: Request) -> list[dict[str, object]]:
    repo = request.app.state.repo
    return [m.model_dump(by_alias=True) for m in repo.list_matches(get_request_auth(request))]


@router.post("/matches/{match_id}/adjudicate")
async def adjudicate_match(
    match_id: str,
    body: AdjudicateRequest,
    request: Request,
) -> dict[str, object]:
    repo = request.app.state.repo
    updated = repo.adjudicate_match(match_id, body.decision)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Match {match_id!r} not found")
    return {"id": updated.id, "status": updated.status}


@router.get("/flags")
async def list_flags(request: Request) -> list[dict[str, object]]:
    repo = request.app.state.repo
    return [f.model_dump(by_alias=True) for f in repo.list_flags(get_request_auth(request))]


@router.post("/flags", status_code=status.HTTP_201_CREATED)
async def create_flag(body: CreateFlagRequest, request: Request) -> dict[str, object]:
    repo = request.app.state.repo
    flag = FlaggedIssue(
        id=f"flag-{uuid4().hex[:8]}",
        account_id=body.account_id,
        account_name=body.account_name,
        claim_label=body.claim_label,
        note=body.note,
        reported_by=body.reported_by,
        reported_at=datetime.now(timezone.utc).date().isoformat(),
        status="open",
    )
    created = repo.create_flag(flag)
    return created.model_dump(by_alias=True)


@router.post("/flags/{flag_id}/resolve")
async def resolve_flag(flag_id: str, request: Request) -> dict[str, object]:
    repo = request.app.state.repo
    updated = repo.resolve_flag(flag_id)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id!r} not found")
    return {"id": updated.id, "status": updated.status}
