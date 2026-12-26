"""Minimal SCIM 2.0 receiver service for users, groups, and territory assignments."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.auth import RoleType


class SCIMUserPayload(BaseModel):
    external_id: str = Field(min_length=1)
    user_name: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    role: RoleType = "rep"
    active: bool = True
    territories: list[str] = Field(default_factory=list)


class SCIMGroupPayload(BaseModel):
    external_id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    member_external_ids: list[str] = Field(default_factory=list)


@dataclass
class SCIMUserRecord:
    user_id: str
    tenant_id: str
    external_id: str
    user_name: str
    display_name: str
    role: RoleType
    active: bool
    territories: list[str]
    updated_at: datetime


@dataclass
class SCIMGroupRecord:
    group_id: str
    tenant_id: str
    external_id: str
    display_name: str
    member_external_ids: list[str]
    updated_at: datetime


@dataclass
class SCIMSyncService:
    """In-memory / DB-adaptable SCIM 2.0 directory sync for users, groups, and territories."""

    users: dict[tuple[str, str], SCIMUserRecord] = field(default_factory=dict)
    groups: dict[tuple[str, str], SCIMGroupRecord] = field(default_factory=dict)

    def upsert_user(self, tenant_id: str, payload: SCIMUserPayload) -> SCIMUserRecord:
        key = (tenant_id, payload.external_id)
        existing = self.users.get(key)
        now = datetime.now(timezone.utc)
        territories = list(dict.fromkeys(payload.territories)) if payload.active else []
        record = SCIMUserRecord(
            user_id=existing.user_id if existing else str(uuid4()),
            tenant_id=tenant_id,
            external_id=payload.external_id,
            user_name=payload.user_name,
            display_name=payload.display_name,
            role=payload.role,
            active=payload.active,
            territories=territories,
            updated_at=now,
        )
        self.users[key] = record
        return record

    def deprovision_user(self, tenant_id: str, external_id: str) -> SCIMUserRecord | None:
        """Immediately deactivate user and strip territory assignments on SCIM offboarding."""
        key = (tenant_id, external_id)
        existing = self.users.get(key)
        if existing is None:
            return None
        existing.active = False
        existing.territories = []
        existing.updated_at = datetime.now(timezone.utc)
        return existing

    def upsert_group(self, tenant_id: str, payload: SCIMGroupPayload) -> SCIMGroupRecord:
        key = (tenant_id, payload.external_id)
        existing = self.groups.get(key)
        record = SCIMGroupRecord(
            group_id=existing.group_id if existing else str(uuid4()),
            tenant_id=tenant_id,
            external_id=payload.external_id,
            display_name=payload.display_name,
            member_external_ids=list(dict.fromkeys(payload.member_external_ids)),
            updated_at=datetime.now(timezone.utc),
        )
        self.groups[key] = record
        return record

    def get_user_territories(self, tenant_id: str, external_id: str) -> tuple[str, ...]:
        user = self.users.get((tenant_id, external_id))
        if user is None or not user.active:
            return ()
        return tuple(user.territories)
