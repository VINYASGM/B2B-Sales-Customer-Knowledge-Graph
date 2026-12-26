"""Signals feed and human-approved outreach draft endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.routers import get_request_auth

router = APIRouter(prefix="/api", tags=["signals"])


@router.get("/signals")
async def list_signals(request: Request) -> list[dict[str, object]]:
    repo = request.app.state.repo
    signals = repo.list_signals(get_request_auth(request))
    return [s.model_dump(by_alias=True) for s in signals]


@router.post("/drafts/{draft_id}/approve")
async def approve_draft(draft_id: str, request: Request) -> dict[str, object]:
    repo = request.app.state.repo
    repo.approve_draft(draft_id)
    return {"id": draft_id, "approved": True}
