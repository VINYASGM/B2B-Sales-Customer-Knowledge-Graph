"""Stewardship possible-match adjudication, rollback, health gauges, audit, and Flag-and-Log endpoints."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.er.normalizer import validate_gstin, validate_pan
from app.graph.contracts import AuthContext, CamelModel, DataHealthGauge, FlaggedIssue
from app.ingestion.writeback import (
    PostgresWriteBackStore,
    WriteBackFieldDiff,
    WriteBackMode,
    WriteBackPlan,
    WriteBackTarget,
    approve_writeback_plan,
    build_writeback_plan,
    execute_writeback_plan,
)
from app.routers import STEWARD_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api/stewardship", tags=["stewardship"])


class AdjudicateRequest(CamelModel):
    decision: Literal["merged", "split"]


class CreateFlagRequest(CamelModel):
    account_id: str
    account_name: str
    claim_label: str
    note: str
    reported_by: str


class WriteBackPreviewRequest(CamelModel):
    account_id: str
    target_system: WriteBackTarget
    diffs: list[WriteBackFieldDiff]


class WriteBackApproveRequest(CamelModel):
    expected_sha256: str


class WriteBackExecuteRequest(CamelModel):
    mode: WriteBackMode = "replay"
    endpoint_url: str | None = None


def _get_writeback_store(request: Request) -> PostgresWriteBackStore | dict[tuple[str, str], WriteBackPlan]:
    store = getattr(request.app.state, "writeback_store", None)
    if store is not None:
        return store
    engine = getattr(request.app.state.repo, "_sync_engine", None)
    if getattr(request.app.state, "storage_backend", "memory") == "postgres" and engine is not None:
        pg_store = PostgresWriteBackStore(engine=engine)
        request.app.state.writeback_store = pg_store
        return pg_store
    mem = getattr(request.app.state, "writeback_plans", None)
    if mem is None:
        mem = {}
        request.app.state.writeback_plans = mem
    return mem


def _wb_save(
    store: PostgresWriteBackStore | dict[tuple[str, str], WriteBackPlan],
    plan: WriteBackPlan,
) -> WriteBackPlan:
    if isinstance(store, PostgresWriteBackStore):
        return store.save(plan)
    store[(plan.tenant_id, plan.plan_id)] = plan
    return plan


def _wb_get(
    store: PostgresWriteBackStore | dict[tuple[str, str], WriteBackPlan],
    tenant_id: str,
    plan_id: str,
) -> WriteBackPlan | None:
    if isinstance(store, PostgresWriteBackStore):
        return store.get(tenant_id, plan_id)
    return store.get((tenant_id, plan_id))


def _wb_list(
    store: PostgresWriteBackStore | dict[tuple[str, str], WriteBackPlan],
    tenant_id: str,
) -> list[WriteBackPlan]:
    if isinstance(store, PostgresWriteBackStore):
        return store.list_for_tenant(tenant_id)
    plans = [plan for (tid, _), plan in store.items() if tid == tenant_id]
    plans.sort(key=lambda p: p.created_at, reverse=True)
    return plans


@router.get("/matches")
async def list_matches(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    return [m.model_dump(by_alias=True) for m in repo.list_matches(auth)]


@router.post("/matches/{match_id}/adjudicate")
async def adjudicate_match(
    match_id: str,
    body: AdjudicateRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    updated = repo.adjudicate_match(match_id, body.decision, auth)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Match {match_id!r} not found")
    record_audit_event(
        request,
        action=f"stewardship.match.{body.decision}",
        resource=f"match:{match_id}",
        metadata={"decision": body.decision},
    )
    return {"id": updated.id, "status": updated.status}


@router.post("/matches/{match_id}/rollback")
async def rollback_match(
    match_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    try:
        reverted = repo.rollback_match(match_id, auth)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if reverted is None:
        raise HTTPException(status_code=404, detail=f"Match {match_id!r} not found")
    record_audit_event(
        request,
        action="stewardship.match.rollback",
        resource=f"match:{match_id}",
        metadata={"status": reverted.status},
    )
    return {"id": reverted.id, "status": reverted.status}


@router.get("/health")
async def get_stewardship_health(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    """Compute the 5 continuous Data-Health gauges dynamically from repository state."""
    repo = request.app.state.repo
    accounts = repo.list_accounts(auth)
    matches = repo.list_matches(auth)

    if not accounts:
        gauges = [
            DataHealthGauge(id="dup", label="Duplicate Cluster Rate", value="0.0%", target="< 2.0%", healthy=True),
            DataHealthGauge(id="route", label="Routing Completeness", value="0.0%", target=">= 95%", healthy=False),
            DataHealthGauge(id="emp", label="Employer & PAN Accuracy", value="0.0%", target=">= 92%", healthy=False),
            DataHealthGauge(id="tax", label="GSTIN State Code Validity", value="0.0%", target=">= 98%", healthy=False),
            DataHealthGauge(id="fresh", label="Contacts Fresh (<= 90d)", value="0.0%", target=">= 85%", healthy=False),
        ]
        return [g.model_dump(by_alias=True) for g in gauges]

    pending_matches = sum(1 for m in matches if m.status == "pending")
    dup_rate = (pending_matches / max(1, len(accounts))) * 100.0
    routed = sum(1 for a in accounts if a.owner and a.owner != "Unassigned")
    route_pct = (routed / len(accounts)) * 100.0
    valid_pans = sum(1 for a in accounts if validate_pan(a.hierarchy.pan).is_valid)
    pan_pct = (valid_pans / len(accounts)) * 100.0
    valid_gstins = sum(1 for a in accounts if validate_gstin(a.hierarchy.gstin, verify_checksum=False).is_valid)
    gstin_pct = (valid_gstins / len(accounts)) * 100.0

    all_contacts = [s for a in accounts for s in a.stakeholders]
    if all_contacts:
        fresh_contacts = sum(1 for s in all_contacts if not s.stale_over_90d)
        fresh_pct = (fresh_contacts / len(all_contacts)) * 100.0
    else:
        fresh_pct = 100.0

    gauges = [
        DataHealthGauge(
            id="dup",
            label="Duplicate Cluster Rate",
            value=f"{dup_rate:.1f}%",
            target="< 2.0%",
            healthy=dup_rate < 2.0,
        ),
        DataHealthGauge(
            id="route",
            label="Routing Completeness",
            value=f"{route_pct:.1f}%",
            target=">= 95%",
            healthy=route_pct >= 95.0,
        ),
        DataHealthGauge(
            id="emp",
            label="Employer & PAN Accuracy",
            value=f"{pan_pct:.1f}%",
            target=">= 92%",
            healthy=pan_pct >= 92.0,
        ),
        DataHealthGauge(
            id="tax",
            label="GSTIN State Code Validity",
            value=f"{gstin_pct:.1f}%",
            target=">= 98%",
            healthy=gstin_pct >= 98.0,
        ),
        DataHealthGauge(
            id="fresh",
            label="Contacts Fresh (<= 90d)",
            value=f"{fresh_pct:.1f}%",
            target=">= 85%",
            healthy=fresh_pct >= 85.0,
        ),
    ]
    return [g.model_dump(by_alias=True) for g in gauges]


@router.get("/audit")
async def list_audit_events(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, object]]:
    logger = getattr(request.app.state, "audit_logger", None)
    if logger is None:
        return []
    list_fn = getattr(logger, "list_events", None)
    if callable(list_fn):
        events = list_fn(auth.tenant_id, limit=limit, offset=offset)
        if not isinstance(events, list):
            return []
        return [e.model_dump(by_alias=True) for e in events]
    events = getattr(logger, "events", None)
    if events is None:
        return []
    tenant_events = [e for e in reversed(events) if e.tenant_id == auth.tenant_id]
    return [e.model_dump(by_alias=True) for e in tenant_events[offset : offset + limit]]


@router.get("/flags")
async def list_flags(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    repo = request.app.state.repo
    return [f.model_dump(by_alias=True) for f in repo.list_flags(auth)]


@router.post("/flags", status_code=status.HTTP_201_CREATED)
async def create_flag(
    body: CreateFlagRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    flag = FlaggedIssue(
        id=f"flag-{uuid4().hex[:8]}",
        account_id=body.account_id,
        account_name=body.account_name,
        claim_label=body.claim_label,
        note=body.note,
        reported_by=body.reported_by,
        reported_at=datetime.now(UTC).date().isoformat(),
        status="open",
    )
    try:
        created = repo.create_flag(flag, auth)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    record_audit_event(
        request,
        action="stewardship.flag.create",
        resource=f"flag:{created.id}",
        metadata={"accountId": created.account_id, "claimLabel": created.claim_label},
    )
    return created.model_dump(by_alias=True)


@router.post("/flags/{flag_id}/resolve")
async def resolve_flag(
    flag_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    updated = repo.resolve_flag(flag_id, auth)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Flag {flag_id!r} not found")
    record_audit_event(
        request,
        action="stewardship.flag.resolve",
        resource=f"flag:{flag_id}",
    )
    return {"id": updated.id, "status": updated.status}


@router.get("/writebacks")
async def list_writeback_plans(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    plans = _wb_list(_get_writeback_store(request), auth.tenant_id)
    return [p.model_dump(by_alias=True) for p in plans]


@router.post("/writebacks/preview", status_code=status.HTTP_201_CREATED)
async def preview_writeback(
    body: WriteBackPreviewRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account(body.account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {body.account_id!r} not found")
    try:
        plan = build_writeback_plan(
            account=account,
            target_system=body.target_system,
            diffs=body.diffs,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    _wb_save(_get_writeback_store(request), plan)
    record_audit_event(
        request,
        action="stewardship.writeback.preview",
        resource=f"writeback:{plan.plan_id}",
        metadata={
            "target_system": plan.target_system,
            "account_id": plan.account_id,
            "status": plan.status,
            "diff_count": len(plan.diffs),
        },
    )
    return plan.model_dump(by_alias=True)


@router.post("/writebacks/{plan_id}/approve")
async def approve_writeback(
    plan_id: str,
    body: WriteBackApproveRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    store = _get_writeback_store(request)
    plan = _wb_get(store, auth.tenant_id, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail=f"Write-back plan {plan_id!r} not found")
    account = request.app.state.repo.get_account(plan.account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {plan.account_id!r} not found")
    try:
        approved = approve_writeback_plan(
            plan,
            approver_id=auth.subject_id,
            expected_sha256=body.expected_sha256,
            current_resolution_version=account.contested_cluster.resolution_version,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    _wb_save(store, approved)
    record_audit_event(
        request,
        action="stewardship.writeback.approve",
        resource=f"writeback:{plan_id}",
        metadata={"target_system": approved.target_system, "plan_sha256": approved.plan_sha256},
    )
    return approved.model_dump(by_alias=True)


@router.post("/writebacks/{plan_id}/execute")
async def execute_writeback(
    plan_id: str,
    body: WriteBackExecuteRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    store = _get_writeback_store(request)
    plan = _wb_get(store, auth.tenant_id, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail=f"Write-back plan {plan_id!r} not found")
    account = request.app.state.repo.get_account(plan.account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {plan.account_id!r} not found")
    try:
        executed = execute_writeback_plan(
            plan,
            account=account,
            mode=body.mode,
            endpoint_url=body.endpoint_url,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    _wb_save(store, executed)
    record_audit_event(
        request,
        action="stewardship.writeback.execute",
        resource=f"writeback:{plan_id}",
        metadata={
            "target_system": executed.target_system,
            "mode": executed.execution_mode,
            "remote_id": executed.remote_id,
        },
    )
    return executed.model_dump(by_alias=True)
