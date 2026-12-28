"""Full-canvas global Knowledge Graph REST endpoint with dual bi-temporal filtering."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request

from app.graph.contracts import AuthContext, EpistemicKind
from app.routers import require_rest_auth

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.get("")
async def get_global_graph(
    request: Request,
    as_of: str | None = Query(default=None),
    system_as_of: str | None = Query(default=None),
    compare_as_of: str | None = Query(default=None),
    conglomerate: str | None = Query(default=None),
    territory: str | None = Query(default=None),
    entity_kind: Literal["all", "company", "person"] = Query(default="all"),
    epistemic: EpistemicKind | None = Query(default=None),
    only_conflicts: bool = Query(default=False),
    only_fires: bool = Query(default=False),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    graph = repo.query_global_graph(
        auth,
        as_of=as_of,
        system_as_of=system_as_of,
        compare_as_of=compare_as_of,
        conglomerate=conglomerate,
        territory=territory,
        entity_kind=entity_kind,
        epistemic=epistemic,
        only_conflicts=only_conflicts,
        only_fires=only_fires,
    )
    return graph.model_dump(by_alias=True)
