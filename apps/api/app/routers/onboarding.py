"""Shadow-mode read-only onboarding preview endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import Field

from app.graph.contracts import CamelModel
from app.routers import get_request_auth

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


class OnboardingPreviewRequest(CamelModel):
    sources: list[str] = Field(default_factory=list)


@router.post("/preview")
async def preview_onboarding(
    body: OnboardingPreviewRequest,
    request: Request,
) -> dict[str, object]:
    repo = request.app.state.repo
    auth = get_request_auth(request)
    accounts = repo.list_accounts(auth)
    matches = repo.list_matches(auth)
    flagship = accounts[0].id if accounts else None
    return {
        "zeroMutations": True,
        "sourcesAnalyzed": body.sources,
        "resolvedClusters": len(accounts),
        "panGstinLinkedPct": 100 if accounts else 0,
        "contestedQueued": sum(1 for m in matches if m.status == "pending"),
        "flagshipAccountId": flagship,
    }
