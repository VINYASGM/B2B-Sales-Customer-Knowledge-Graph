"""Account hub REST + SSE brief streaming endpoints."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel, EvidenceReviewAction, SemanticSearchHit
from app.graph.tei import EmbeddingDimensionError
from app.ingestion.customer_service import ingest_customer_content
from app.packs.hardware_design_in import assess_hardware_design_in
from app.routers import (
    DRAFT_APPROVER_ROLES,
    SSE_HEADERS,
    STEWARD_ROLES,
    format_sse_event,
    record_audit_event,
    require_rest_auth,
)
from app.workflows.account_brief import AccountBriefWorkflow, match_accounts_by_lookup
from app.workflows.champion_graph import find_warm_intro_paths
from app.workflows.collaboration import (
    InMemoryCollaborationStore,
    PostgresCollaborationStore,
    create_account_note,
    create_brief_snapshot,
)
from app.workflows.next_need_signals import infer_account_next_needs
from app.workflows.objection_coach import build_readiness_coach
from app.workflows.whitespace import build_whitespace_matrix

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


class BomCheckPart(CamelModel):
    part_number: str = Field(min_length=1, max_length=120)
    quantity: int = Field(default=1, ge=1)


class BomCheckRequest(CamelModel):
    parts: list[BomCheckPart] = Field(default_factory=list)


class CreateSnapshotRequest(CamelModel):
    summary: str = Field(min_length=1, max_length=1000)
    ttl_hours: int = Field(default=168, ge=1, le=2160)


class CreateNoteRequest(CamelModel):
    body: str = Field(min_length=1, max_length=4000)


def _get_collab_store(request: Request) -> PostgresCollaborationStore | InMemoryCollaborationStore:
    store = getattr(request.app.state, "collab_store", None)
    if store is not None:
        return store
    engine = getattr(request.app.state.repo, "_sync_engine", None)
    if getattr(request.app.state, "storage_backend", "memory") == "postgres" and engine is not None:
        pg_store = PostgresCollaborationStore(engine=engine)
        request.app.state.collab_store = pg_store
        return pg_store
    mem = InMemoryCollaborationStore()
    request.app.state.collab_store = mem
    return mem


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


@router.get("/lookup")
async def lookup_accounts(
    request: Request,
    q: str = Query(default=""),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    accounts = request.app.state.repo.list_accounts(auth)
    hits = match_accounts_by_lookup(accounts, q)
    record_audit_event(
        request,
        action="account.lookup",
        resource="accounts:lookup",
        metadata={"matchCount": len(hits)},
    )
    return [h.model_dump(by_alias=True) for h in hits]


@router.get("/whitespace")
async def get_whitespace_matrix(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    accounts = repo.list_accounts(auth)
    matrix = build_whitespace_matrix(accounts)
    record_audit_event(
        request,
        action="account.whitespace_matrix",
        resource="accounts:whitespace",
        outcome="allowed",
        metadata={"total_accounts": matrix.total_accounts},
    )
    return matrix.model_dump(by_alias=True)


class EvidenceReviewRequest(CamelModel):
    action: EvidenceReviewAction
    winning_source: str | None = Field(default=None, max_length=200)
    note: str | None = Field(default=None, max_length=2000)


@router.get("/{account_id}")
async def get_account(
    account_id: str,
    request: Request,
    as_of: str | None = Query(default=None),
    system_as_of: str | None = Query(default=None),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account_at_time(
        account_id,
        auth,
        as_of=as_of,
        system_as_of=system_as_of,
    )
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    payload = account.model_dump(by_alias=True)
    if as_of is not None:
        payload["asOf"] = as_of
    if system_as_of is not None:
        payload["systemAsOf"] = system_as_of
    return payload


@router.get("/{account_id}/evidence")
async def get_account_evidence(
    account_id: str,
    request: Request,
    node_id: str | None = Query(default=None),
    edge_id: str | None = Query(default=None),
    provenance_id: str | None = Query(default=None),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    bundle = repo.get_evidence_bundle(
        account_id,
        auth,
        node_id=node_id,
        edge_id=edge_id,
        provenance_id=provenance_id,
    )
    if bundle is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    return bundle.model_dump(by_alias=True)


@router.post("/{account_id}/evidence/{provenance_id}/review", status_code=status.HTTP_201_CREATED)
async def review_account_evidence(
    account_id: str,
    provenance_id: str,
    body: EvidenceReviewRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    if body.action == "conflict_resolved" and not (
        auth.is_admin or any(r.lower() in STEWARD_ROLES for r in auth.roles)
    ):
        record_audit_event(
            request,
            action="evidence.review",
            resource=f"account:{account_id}:prov:{provenance_id}",
            outcome="denied",
            metadata={"reason": "steward_role_required", "action": body.action},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Resolving source conflicts requires steward or admin role.",
        )
    repo = request.app.state.repo
    try:
        review = repo.review_evidence(
            account_id,
            provenance_id,
            body.action,
            auth,
            winning_source=body.winning_source,
            note=body.note,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    record_audit_event(
        request,
        action="evidence.review",
        resource=f"account:{account_id}:prov:{provenance_id}",
        outcome="allowed",
        metadata={"reviewAction": body.action, "winningSource": body.winning_source},
    )
    return review.model_dump(by_alias=True)


@router.get("/{account_id}/brief")
async def get_account_brief(
    account_id: str,
    request: Request,
    as_of: str | None = Query(default=None),
    system_as_of: str | None = Query(default=None),
    max_hops: int = Query(default=2, ge=1, le=2),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account_at_time(
        account_id,
        auth,
        as_of=as_of,
        system_as_of=system_as_of,
    )
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    health_entries = repo.list_source_health(auth)
    unreachable = {e.source_system for e in health_entries if e.status == "unreachable"}
    penalties = {e.source_system: e.penalty for e in health_entries if e.status != "healthy"}
    peer_accounts = repo.list_accounts(auth)
    custom_entities = repo.list_custom_entities(auth, account_id=account_id)
    workflow: AccountBriefWorkflow = request.app.state.brief_workflow
    brief = await workflow.build_brief(
        account=account,
        auth=auth,
        raw_text_hits=[ev.summary for ev in account.timeline[:3]],
        cached_public_snapshot="Cached statutory status available",
        max_hops=max_hops,
        unreachable_sources=unreachable,
        source_penalties=penalties,
        peer_accounts=peer_accounts,
        custom_entities=custom_entities,
    )
    return brief.model_dump(by_alias=True)


@router.get("/{account_id}/next-needs")
async def get_account_next_needs(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    peers = repo.list_accounts(auth)
    health_entries = repo.list_source_health(auth)
    unreachable = {e.source_system for e in health_entries if e.status == "unreachable"}
    penalties = {e.source_system: e.penalty for e in health_entries if e.status != "healthy"}
    inf = infer_account_next_needs(
        account,
        peers,
        unreachable_sources=unreachable,
        source_penalties=penalties,
    )
    return inf.model_dump(by_alias=True)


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


@router.get("/{account_id}/hardware-design-in")
async def get_hardware_design_in(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    account = request.app.state.repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    return assess_hardware_design_in(account).model_dump(by_alias=True)


@router.post("/{account_id}/hardware-design-in/bom-check")
async def check_hardware_bom(
    account_id: str,
    body: BomCheckRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    account = request.app.state.repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    parts = [p.model_dump(by_alias=False) for p in body.parts]
    report = assess_hardware_design_in(account, bom_parts=parts)
    record_audit_event(
        request,
        action="account.hardware_bom_check",
        resource=f"account:{account_id}",
        metadata={"parts_checked": len(parts), "alerts": len(report.obsolescence_alerts)},
    )
    return report.model_dump(by_alias=True)


@router.get("/{account_id}/snapshots")
async def list_brief_snapshots(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    if request.app.state.repo.get_account(account_id, auth) is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    store = _get_collab_store(request)
    return [s.model_dump(by_alias=True) for s in store.list_snapshots(auth.tenant_id, account_id)]


@router.post("/{account_id}/snapshots", status_code=status.HTTP_201_CREATED)
async def create_snapshot_route(
    account_id: str,
    body: CreateSnapshotRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    account = request.app.state.repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    snapshot = create_brief_snapshot(
        account,
        created_by=auth.subject_id,
        summary=body.summary,
        ttl_hours=body.ttl_hours,
    )
    _get_collab_store(request).save_snapshot(snapshot)
    record_audit_event(
        request,
        action="account.snapshot.create",
        resource=f"snapshot:{snapshot.snapshot_id}",
        metadata={"account_id": account_id, "resolution_version": snapshot.resolution_version},
    )
    return snapshot.model_dump(by_alias=True)


@router.get("/{account_id}/notes")
async def list_account_notes(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    if request.app.state.repo.get_account(account_id, auth) is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    store = _get_collab_store(request)
    return [n.model_dump(by_alias=True) for n in store.list_notes(auth.tenant_id, account_id)]


@router.post("/{account_id}/notes", status_code=status.HTTP_201_CREATED)
async def create_account_note_route(
    account_id: str,
    body: CreateNoteRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    if request.app.state.repo.get_account(account_id, auth) is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    note = create_account_note(
        tenant_id=auth.tenant_id,
        account_id=account_id,
        author_id=auth.subject_id,
        body=body.body,
    )
    _get_collab_store(request).save_note(note)
    record_audit_event(
        request,
        action="account.note.create",
        resource=f"note:{note.note_id}",
        metadata={"account_id": account_id, "mention_count": len(note.mentions)},
    )
    return note.model_dump(by_alias=True)


@router.get("/{account_id}/warm-intros")
async def get_warm_intros(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    account = repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    all_authorized = repo.list_accounts(auth)
    return find_warm_intro_paths(account, all_authorized).model_dump(by_alias=True)


@router.get("/{account_id}/readiness-coach")
async def get_readiness_coach(
    account_id: str,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    account = request.app.state.repo.get_account(account_id, auth)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id!r} not found")
    return build_readiness_coach(account).model_dump(by_alias=True)
