"""Shadow-mode preview and live customer ingestion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel
from app.ingestion.customer_service import ingest_customer_content
from app.ingestion.models import EpisodeFormat
from app.routers import STEWARD_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


class OnboardingPreviewRequest(CamelModel):
    sources: list[str] = Field(default_factory=list)
    content: str | None = None
    format: EpisodeFormat = "json"
    source_system: str = "shadow_upload"


class OnboardingIngestRequest(CamelModel):
    content: str
    format: EpisodeFormat = "json"
    source_system: str = "shadow_upload"


@router.post("/preview")
async def preview_onboarding(
    body: OnboardingPreviewRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    if body.content is not None:
        summary = ingest_customer_content(
            repo=repo,
            auth=auth,
            content=body.content,
            fmt=body.format,
            source_system=body.source_system,
            dry_run=True,
        )
        accounts = repo.list_accounts(auth)
        valid_pan_gstin = sum(1 for p in summary.previews if p.pan or p.gstin)
        pct = round((valid_pan_gstin / len(summary.previews)) * 100) if summary.previews else 0
        return {
            **summary.model_dump(by_alias=True),
            "sourcesAnalyzed": body.sources or [body.source_system],
            "resolvedClusters": summary.new_accounts_created + summary.accounts_merged,
            "panGstinLinkedPct": pct,
            "contestedQueued": summary.possible_matches_queued,
            "flagshipAccountId": accounts[0].id if accounts else None,
        }

    accounts = repo.list_accounts(auth)
    matches = repo.list_matches(auth)
    flagship = accounts[0].id if accounts else None
    linked = sum(1 for a in accounts if a.hierarchy.pan and a.hierarchy.pan != "PENDING")
    return {
        "zeroMutations": True,
        "sourcesAnalyzed": body.sources,
        "resolvedClusters": len(accounts),
        "panGstinLinkedPct": round((linked / len(accounts)) * 100) if accounts else 0,
        "contestedQueued": sum(1 for m in matches if m.status == "pending"),
        "flagshipAccountId": flagship,
    }


@router.post("/ingest")
async def ingest_onboarding(
    body: OnboardingIngestRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    if not body.content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ingestion content cannot be empty.",
        )
    repo = request.app.state.repo
    summary = ingest_customer_content(
        repo=repo,
        auth=auth,
        content=body.content,
        fmt=body.format,
        source_system=body.source_system,
        dry_run=False,
    )
    record_audit_event(
        request,
        action="onboarding.ingest",
        resource=f"source:{body.source_system}",
        outcome="allowed" if summary.records_accepted > 0 else "error",
        metadata={
            "format": body.format,
            "accepted": summary.records_accepted,
            "rejected": summary.records_rejected,
            "newAccounts": summary.new_accounts_created,
            "merged": summary.accounts_merged,
            "possibleMatches": summary.possible_matches_queued,
        },
    )
    if summary.records_accepted == 0 and summary.records_rejected > 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "All records failed validation.",
                "errors": [e.model_dump(by_alias=True) for e in summary.errors],
            },
        )
    return summary.model_dump(by_alias=True)
