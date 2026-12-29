"""DPDP Act 2023 / Rules 2025 compliance router: 22-language notices, grievances, erasure, suppressions."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import Field

from app.compliance.dpdp import (
    ComplianceViolationError,
    DPDPNoticeMetadata,
    ErasureJob,
    GrievanceTicket,
    PostgresDPDPStore,
)
from app.compliance.suppression import IdentifierType, SuppressionChannel
from app.graph.contracts import AuthContext, CamelModel
from app.routers import STEWARD_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api/compliance", tags=["compliance"])


class RegisterNoticeRequest(CamelModel):
    version: str = Field(min_length=1)
    language_code: str = Field(min_length=2, max_length=10)
    notice_text: str = Field(min_length=1)
    section_3c_ii_exempt: bool = False


class SubmitGrievanceRequest(CamelModel):
    principal_identifier: str = Field(min_length=1)
    identifier_type: IdentifierType = "email"
    request_type: Literal["access", "correction", "erasure", "withdrawal", "grievance"] = "grievance"


class ScheduleErasureRequest(CamelModel):
    principal_identifier: str = Field(min_length=1)
    identifier_type: IdentifierType = "email"
    notice_sent_at: datetime | None = None


class ExecuteErasureRequest(CamelModel):
    principal_identifier: str = Field(min_length=1)


class CreateSuppressionRequest(CamelModel):
    identifier: str = Field(min_length=1)
    identifier_type: IdentifierType = "email"
    channel: SuppressionChannel = "all"
    source: str = "user_opt_out"


def _notice_dict(n: DPDPNoticeMetadata) -> dict[str, object]:
    return {
        "noticeId": n.notice_id,
        "tenantId": n.tenant_id,
        "version": n.version,
        "languageCode": n.language_code,
        "section3cIiExempt": n.section_3c_ii_exempt,
        "noticeTextSha256": n.notice_text_sha256,
        "publishedAt": n.published_at.isoformat(),
    }


def _grievance_dict(t: GrievanceTicket) -> dict[str, object]:
    return {
        "grievanceId": t.grievance_id,
        "tenantId": t.tenant_id,
        "principalHash": t.principal_hash,
        "requestType": t.request_type,
        "status": t.status,
        "submittedAt": t.submitted_at.isoformat(),
        "dueAt": t.due_at.isoformat(),
        "resolvedAt": t.resolved_at.isoformat() if t.resolved_at else None,
    }


def _erasure_dict(j: ErasureJob) -> dict[str, object]:
    return {
        "erasureJobId": j.erasure_job_id,
        "tenantId": j.tenant_id,
        "principalHash": j.principal_hash,
        "identifierType": j.identifier_type,
        "status": j.status,
        "noticeSentAt": j.notice_sent_at.isoformat(),
        "executeAfter": j.execute_after.isoformat(),
        "completedAt": j.completed_at.isoformat() if j.completed_at else None,
    }


@router.post("/notices", status_code=status.HTTP_201_CREATED)
async def register_notice(
    body: RegisterNoticeRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    try:
        if isinstance(dpdp_store, PostgresDPDPStore):
            meta = dpdp_store.register_notice(
                tenant_id=auth.tenant_id,
                version=body.version,
                language_code=body.language_code,
                notice_text=body.notice_text,
                section_3c_ii_exempt=body.section_3c_ii_exempt,
            )
        else:
            meta = request.app.state.notice_registry.register_notice(
                tenant_id=auth.tenant_id,
                version=body.version,
                language_code=body.language_code,
                notice_text=body.notice_text,
                section_3c_ii_exempt=body.section_3c_ii_exempt,
            )
    except ComplianceViolationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    record_audit_event(
        request,
        action="compliance.notice.register",
        resource=f"notice:{meta.version}:{meta.language_code}",
        metadata={"languageCode": meta.language_code, "section3cIiExempt": meta.section_3c_ii_exempt},
    )
    return _notice_dict(meta)


@router.get("/notices")
async def list_notices(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        notices = dpdp_store.list_notices(auth.tenant_id)
    else:
        notices = request.app.state.notice_registry.list_notices(auth.tenant_id)
    return [_notice_dict(n) for n in notices]


@router.post("/grievances", status_code=status.HTTP_201_CREATED)
async def submit_grievance(
    body: SubmitGrievanceRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        ticket = dpdp_store.submit_grievance(
            tenant_id=auth.tenant_id,
            principal_identifier=body.principal_identifier,
            identifier_type=body.identifier_type,
            request_type=body.request_type,
        )
    else:
        ticket = request.app.state.grievance_workflow.submit(
            tenant_id=auth.tenant_id,
            principal_identifier=body.principal_identifier,
            identifier_type=body.identifier_type,
            request_type=body.request_type,
        )
    record_audit_event(
        request,
        action="compliance.grievance.submit",
        resource=f"grievance:{ticket.grievance_id}",
        metadata={"requestType": ticket.request_type},
    )
    return _grievance_dict(ticket)


@router.get("/grievances")
async def list_grievances(
    request: Request,
    overdue_only: bool = Query(default=False, alias="overdueOnly"),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        tickets = dpdp_store.list_grievances(auth.tenant_id, overdue_only=overdue_only)
    else:
        tickets = request.app.state.grievance_workflow.list_for_tenant(
            auth.tenant_id, overdue_only=overdue_only
        )
    return [_grievance_dict(t) for t in tickets]


@router.post("/grievances/{grievance_id}/resolve")
async def resolve_grievance(
    grievance_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        ticket = dpdp_store.resolve_grievance(auth.tenant_id, grievance_id)
    else:
        wf = request.app.state.grievance_workflow
        existing = wf.tickets.get(grievance_id)
        if existing is None or existing.tenant_id != auth.tenant_id:
            ticket = None
        else:
            ticket = wf.resolve(grievance_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Grievance {grievance_id!r} not found.")
    record_audit_event(
        request,
        action="compliance.grievance.resolve",
        resource=f"grievance:{ticket.grievance_id}",
    )
    return _grievance_dict(ticket)


@router.get("/erasure")
async def list_erasures(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        jobs = dpdp_store.list_erasures(auth.tenant_id)
    else:
        jobs = request.app.state.erasure_workflow.list_for_tenant(auth.tenant_id)
    return [_erasure_dict(j) for j in jobs]


@router.post("/erasure", status_code=status.HTTP_201_CREATED)
async def schedule_erasure(
    body: ScheduleErasureRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    if isinstance(dpdp_store, PostgresDPDPStore):
        job = dpdp_store.schedule_erasure(
            tenant_id=auth.tenant_id,
            principal_identifier=body.principal_identifier,
            identifier_type=body.identifier_type,
            notice_sent_at=body.notice_sent_at,
        )
    else:
        job = request.app.state.erasure_workflow.schedule_erasure(
            tenant_id=auth.tenant_id,
            principal_identifier=body.principal_identifier,
            identifier_type=body.identifier_type,
            notice_sent_at=body.notice_sent_at,
        )
    record_audit_event(
        request,
        action="compliance.erasure.schedule",
        resource=f"erasure:{job.erasure_job_id}",
        metadata={"identifierType": job.identifier_type},
    )
    return _erasure_dict(job)


@router.post("/erasure/{job_id}/execute")
async def execute_erasure(
    job_id: str,
    body: ExecuteErasureRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    suppression_store = request.app.state.suppression_store
    dpdp_store = getattr(request.app.state, "dpdp_store", None)
    try:
        if isinstance(dpdp_store, PostgresDPDPStore):
            job = dpdp_store.execute_erasure(
                tenant_id=auth.tenant_id,
                job_id=job_id,
                principal_identifier=body.principal_identifier,
                suppression_store=suppression_store,
            )
        else:
            wf = request.app.state.erasure_workflow
            existing = wf.jobs.get(job_id)
            if existing is None or existing.tenant_id != auth.tenant_id:
                job = None
            else:
                job = wf.execute_erasure(
                    job_id,
                    principal_identifier=body.principal_identifier,
                    suppression_store=suppression_store,
                    active_contacts={},
                )
    except ComplianceViolationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if job is None:
        raise HTTPException(status_code=404, detail=f"Erasure job {job_id!r} not found.")
    record_audit_event(
        request,
        action="compliance.erasure.execute",
        resource=f"erasure:{job.erasure_job_id}",
        metadata={"status": job.status},
    )
    return _erasure_dict(job)


@router.post("/suppressions", status_code=status.HTTP_201_CREATED)
async def create_suppression(
    body: CreateSuppressionRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    entry = request.app.state.suppression_store.suppress(
        tenant_id=auth.tenant_id,
        identifier=body.identifier,
        identifier_type=body.identifier_type,
        channel=body.channel,
        source=body.source,
    )
    record_audit_event(
        request,
        action="compliance.suppression.add",
        resource=f"suppression:{entry.suppression_id}",
        metadata={"channel": entry.channel, "source": entry.source},
    )
    return {
        "suppressionId": entry.suppression_id,
        "tenantId": entry.tenant_id,
        "identifierHash": entry.identifier_hash,
        "channel": entry.channel,
        "source": entry.source,
        "suppressedAt": entry.suppressed_at.isoformat(),
    }


@router.get("/suppressions")
async def list_suppressions(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    entries = request.app.state.suppression_store.list_suppressions(auth.tenant_id)
    return [
        {
            "suppressionId": e.suppression_id,
            "tenantId": e.tenant_id,
            "identifierHash": e.identifier_hash,
            "channel": e.channel,
            "source": e.source,
            "suppressedAt": e.suppressed_at.isoformat(),
        }
        for e in entries
    ]


@router.get("/connectors")
async def list_connectors(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    from app.ingestion.connectors import PostgresCursorStore, build_default_replay_connectors

    connectors = build_default_replay_connectors()
    cursor_rows: dict[str, dict[str, object]] = {}
    engine = getattr(request.app.state.repo, "_sync_engine", None)
    if getattr(request.app.state, "storage_backend", "memory") == "postgres" and engine is not None:
        cursor_rows = PostgresCursorStore(engine=engine).list_cursors(auth.tenant_id)

    now = datetime.now(UTC)
    out: list[dict[str, object]] = []
    for source_system, connector in connectors.items():
        row = cursor_rows.get(source_system)
        last_synced = row.get("last_synced_at") if row else None
        is_stale = True
        last_synced_iso: str | None = None
        if isinstance(last_synced, datetime):
            synced_utc = last_synced if last_synced.tzinfo else last_synced.replace(tzinfo=UTC)
            last_synced_iso = synced_utc.isoformat()
            age_hours = (now - synced_utc).total_seconds() / 3600.0
            is_stale = age_hours > connector.stale_after_hours
        raw_count = row.get("last_record_count") if row else None
        out.append(
            {
                "sourceSystem": source_system,
                "mode": connector.mode,
                "staleAfterHours": connector.stale_after_hours,
                "lastSyncedAt": last_synced_iso,
                "lastRecordCount": raw_count if isinstance(raw_count, int) else 0,
                "lastError": str(row["last_error"]) if row and row.get("last_error") else None,
                "cursorValue": str(row["cursor_value"]) if row and row.get("cursor_value") else None,
                "isStale": is_stale,
            }
        )
    return out
