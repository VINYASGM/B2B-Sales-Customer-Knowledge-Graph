"""SCIM 2.0 provisioning router (/scim/v2/Users, /scim/v2/Groups) requiring ckg:admin scope."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.scim import SCIMGroupPayload, SCIMGroupRecord, SCIMUserPayload, SCIMUserRecord
from app.graph.contracts import AuthContext
from app.routers import record_audit_event, require_rest_auth

router = APIRouter(prefix="/scim/v2", tags=["scim"])


def _require_scim_admin(
    auth: AuthContext = Depends(require_rest_auth("ckg:admin", required_roles=("admin",))),
) -> AuthContext:
    if "ckg:admin" not in auth.scopes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing required scope: ckg:admin",
        )
    return auth


def _user_dict(rec: SCIMUserRecord) -> dict[str, object]:
    return {
        "user_id": rec.user_id,
        "tenant_id": rec.tenant_id,
        "external_id": rec.external_id,
        "user_name": rec.user_name,
        "display_name": rec.display_name,
        "role": rec.role,
        "active": rec.active,
        "territories": rec.territories,
        "updated_at": rec.updated_at.isoformat(),
    }


def _group_dict(rec: SCIMGroupRecord) -> dict[str, object]:
    return {
        "group_id": rec.group_id,
        "tenant_id": rec.tenant_id,
        "external_id": rec.external_id,
        "display_name": rec.display_name,
        "member_external_ids": rec.member_external_ids,
        "updated_at": rec.updated_at.isoformat(),
    }


@router.get("/Users")
async def list_scim_users(
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    users = request.app.state.scim_store.list_users(auth.tenant_id)
    return {"Resources": [_user_dict(u) for u in users], "totalResults": len(users)}


@router.post("/Users", status_code=status.HTTP_201_CREATED)
async def create_scim_user(
    body: SCIMUserPayload,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    rec = request.app.state.scim_store.upsert_user(auth.tenant_id, body)
    record_audit_event(
        request,
        action="scim.user.upsert",
        resource=f"scim_user:{rec.external_id}",
        metadata={"active": rec.active, "role": rec.role, "territoryCount": len(rec.territories)},
    )
    return _user_dict(rec)


@router.put("/Users/{external_id}")
async def update_scim_user(
    external_id: str,
    body: SCIMUserPayload,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    payload = body.model_copy(update={"external_id": external_id})
    rec = request.app.state.scim_store.upsert_user(auth.tenant_id, payload)
    record_audit_event(
        request,
        action="scim.user.update",
        resource=f"scim_user:{rec.external_id}",
        metadata={"active": rec.active, "role": rec.role, "territoryCount": len(rec.territories)},
    )
    return _user_dict(rec)


@router.delete("/Users/{external_id}")
async def delete_scim_user(
    external_id: str,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    rec = request.app.state.scim_store.deprovision_user(auth.tenant_id, external_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"SCIM user {external_id!r} not found.")
    record_audit_event(
        request,
        action="scim.user.deprovision",
        resource=f"scim_user:{rec.external_id}",
        metadata={"active": False, "territoryCount": 0},
    )
    return _user_dict(rec)


@router.get("/Groups")
async def list_scim_groups(
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    groups = request.app.state.scim_store.list_groups(auth.tenant_id)
    return {"Resources": [_group_dict(g) for g in groups], "totalResults": len(groups)}


@router.post("/Groups", status_code=status.HTTP_201_CREATED)
async def create_scim_group(
    body: SCIMGroupPayload,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    rec = request.app.state.scim_store.upsert_group(auth.tenant_id, body)
    record_audit_event(
        request,
        action="scim.group.upsert",
        resource=f"scim_group:{rec.external_id}",
        metadata={"memberCount": len(rec.member_external_ids)},
    )
    return _group_dict(rec)


@router.put("/Groups/{external_id}")
async def update_scim_group(
    external_id: str,
    body: SCIMGroupPayload,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    payload = body.model_copy(update={"external_id": external_id})
    rec = request.app.state.scim_store.upsert_group(auth.tenant_id, payload)
    record_audit_event(
        request,
        action="scim.group.update",
        resource=f"scim_group:{rec.external_id}",
        metadata={"memberCount": len(rec.member_external_ids)},
    )
    return _group_dict(rec)


@router.delete("/Groups/{external_id}")
async def delete_scim_group(
    external_id: str,
    request: Request,
    auth: AuthContext = Depends(_require_scim_admin),
) -> dict[str, object]:
    deleted = request.app.state.scim_store.delete_group(auth.tenant_id, external_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"SCIM group {external_id!r} not found.")
    record_audit_event(
        request,
        action="scim.group.delete",
        resource=f"scim_group:{external_id}",
    )
    return {"deleted": True, "external_id": external_id}
