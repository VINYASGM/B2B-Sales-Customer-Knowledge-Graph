"""Full-canvas global Knowledge Graph REST endpoint with dual bi-temporal filtering."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import Field

from app.graph.contracts import (
    AuthContext,
    CamelModel,
    CustomEntityRecord,
    CustomFieldType,
    DataClassification,
    EntityTypeDefinition,
    EpistemicKind,
)
from app.routers import STEWARD_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api/graph", tags=["graph"])


class RegisterEntityTypeRequest(CamelModel):
    type_key: str
    display_name: str = Field(min_length=1)
    description: str = Field(default="")
    fields_schema: dict[str, CustomFieldType] = Field(default_factory=dict)
    classification: DataClassification = "business"


class CreateCustomEntityRequest(CamelModel):
    entity_id: str | None = None
    type_key: str
    account_id: str | None = None
    label: str = Field(min_length=1)
    attributes: dict[str, Any] = Field(default_factory=dict)
    provenance_id: str | None = None
    valid_from: str | None = None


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


@router.get("/schema/types")
async def list_entity_types(
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    items = request.app.state.repo.list_entity_types(auth)
    return [i.model_dump(by_alias=True) for i in items]


@router.post("/schema/types", status_code=status.HTTP_201_CREATED)
async def register_entity_type(
    body: RegisterEntityTypeRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    try:
        defn = EntityTypeDefinition(
            type_key=body.type_key,
            display_name=body.display_name,
            description=body.description,
            fields_schema=body.fields_schema,
            classification=body.classification,
            created_at=datetime.now(UTC).isoformat(),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    saved = request.app.state.repo.register_entity_type(defn, auth)
    record_audit_event(
        request,
        action="graph.schema.register_type",
        resource=f"entity_type:{saved.type_key}",
        metadata={"classification": saved.classification},
    )
    return saved.model_dump(by_alias=True)


@router.get("/entities")
async def list_custom_entities(
    request: Request,
    type_key: str | None = Query(default=None),
    account_id: str | None = Query(default=None),
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> list[dict[str, object]]:
    items = request.app.state.repo.list_custom_entities(
        auth,
        type_key=type_key,
        account_id=account_id,
    )
    return [i.model_dump(by_alias=True) for i in items]


@router.post("/entities", status_code=status.HTTP_201_CREATED)
async def create_custom_entity(
    body: CreateCustomEntityRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    repo = request.app.state.repo
    known_types = {t.type_key for t in repo.list_entity_types(auth)}
    if body.type_key.strip().lower() not in known_types:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown custom entity type {body.type_key!r}. Register it first via POST /api/graph/schema/types.",
        )
    now = datetime.now(UTC)
    entity = CustomEntityRecord(
        entity_id=body.entity_id or f"ce-{uuid4().hex[:10]}",
        type_key=body.type_key.strip().lower(),
        account_id=body.account_id,
        label=body.label,
        attributes=body.attributes,
        provenance_id=body.provenance_id,
        valid_from=body.valid_from or now.date().isoformat(),
        ingested_at=now.isoformat(),
    )
    saved = repo.upsert_custom_entity(entity, auth)
    record_audit_event(
        request,
        action="graph.entity.upsert",
        resource=f"custom_entity:{saved.type_key}:{saved.entity_id}",
        metadata={"accountId": saved.account_id},
    )
    return saved.model_dump(by_alias=True)
