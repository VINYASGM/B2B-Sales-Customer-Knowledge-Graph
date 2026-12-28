"""Signals feed and human-approved outreach draft endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.graph.contracts import AuthContext
from app.routers import DRAFT_APPROVER_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api", tags=["signals"])


@router.get("/signals")
async def list_signals(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    signals = repo.list_signals(auth)
    return [s.model_dump(by_alias=True) for s in signals]


@router.post("/drafts/{draft_id}/approve")
async def approve_draft(
    draft_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    try:
        repo.approve_draft(draft_id, auth)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    record_audit_event(
        request,
        action="signal.draft.approve",
        resource=f"draft:{draft_id}",
    )
    return {"id": draft_id, "approved": True}
