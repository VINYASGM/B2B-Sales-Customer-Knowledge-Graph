"""Signals feed and human-approved outreach draft endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.graph.contracts import AuthContext, CamelModel
from app.routers import DRAFT_APPROVER_ROLES, record_audit_event, require_rest_auth
from app.workflows.decision_logs import (
    DecisionOutcome,
    InMemoryDecisionLogStore,
    PostgresDecisionLogStore,
    build_decision_entry,
    compute_signal_calibration,
)
from app.workflows.next_need_signals import infer_account_next_needs
from app.workflows.signal_analytics import compute_signal_analytics

router = APIRouter(prefix="/api", tags=["signals"])


class CreateDecisionRequest(CamelModel):
    account_id: str
    outcome: DecisionOutcome
    signal_bucket: str | None = None
    note: str | None = None


def _get_decision_store(request: Request) -> PostgresDecisionLogStore | InMemoryDecisionLogStore:
    store = getattr(request.app.state, "decision_store", None)
    if store is not None:
        return store
    engine = getattr(request.app.state.repo, "_sync_engine", None)
    if getattr(request.app.state, "storage_backend", "memory") == "postgres" and engine is not None:
        pg_store = PostgresDecisionLogStore(engine=engine)
        request.app.state.decision_store = pg_store
        return pg_store
    mem = InMemoryDecisionLogStore()
    request.app.state.decision_store = mem
    return mem


@router.get("/signals")
async def list_signals(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    signals = repo.list_signals(auth)
    return [s.model_dump(by_alias=True) for s in signals]


@router.get("/signals/inferred")
async def list_inferred_signals(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    accounts = repo.list_accounts(auth)
    health_entries = repo.list_source_health(auth)
    unreachable = {e.source_system for e in health_entries if e.status == "unreachable"}
    penalties = {e.source_system: e.penalty for e in health_entries if e.status != "healthy"}
    inferred = [
        infer_account_next_needs(
            acc,
            accounts,
            unreachable_sources=unreachable,
            source_penalties=penalties,
        ).model_dump(by_alias=True)
        for acc in accounts
    ]
    return inferred


@router.get("/signals/analytics")
async def get_signal_analytics(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    signals = repo.list_signals(auth)
    counter = getattr(repo, "count_approved_drafts", None)
    if callable(counter):
        raw_count = counter(auth)
        approved_count = raw_count if isinstance(raw_count, int) else 0
    else:
        approved_set = getattr(repo, "_approved_drafts", None)
        if isinstance(approved_set, set):
            approved_count = sum(
                1
                for item in approved_set
                if isinstance(item, tuple) and len(item) == 2 and item[0] == auth.tenant_id
            )
        else:
            approved_count = 0
    metrics = compute_signal_analytics(signals, approved_count=approved_count)
    record_audit_event(
        request,
        action="signals.analytics",
        resource="signals:analytics",
        outcome="allowed",
        metadata={"total_signals": metrics.total_signals},
    )
    return metrics.model_dump(by_alias=True)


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


@router.get("/signals/decisions")
async def list_decisions(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    store = _get_decision_store(request)
    return [e.model_dump(by_alias=True) for e in store.list_for_tenant(auth.tenant_id)]


@router.post("/signals/decisions", status_code=status.HTTP_201_CREATED)
async def record_decision(
    body: CreateDecisionRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    account = request.app.state.repo.get_account(body.account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {body.account_id!r} not found")
    entry = build_decision_entry(
        tenant_id=auth.tenant_id,
        account_id=body.account_id,
        actor_id=auth.subject_id,
        outcome=body.outcome,
        signal_bucket=body.signal_bucket,
        resolution_version=account.contested_cluster.resolution_version,
        note=body.note,
    )
    _get_decision_store(request).record(entry)
    record_audit_event(
        request,
        action="signals.decision.record",
        resource=f"decision:{entry.decision_id}",
        metadata={"outcome": entry.outcome, "signal_bucket": entry.signal_bucket},
    )
    return entry.model_dump(by_alias=True)


@router.get("/signals/calibration")
async def get_signal_calibration(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    entries = _get_decision_store(request).list_for_tenant(auth.tenant_id)
    return compute_signal_calibration(entries).model_dump(by_alias=True)
