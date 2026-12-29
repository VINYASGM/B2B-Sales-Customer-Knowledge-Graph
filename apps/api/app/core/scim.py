"""Minimal SCIM 2.0 receiver service for users, groups, and territory assignments."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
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
        now = datetime.now(UTC)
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

    def list_users(self, tenant_id: str) -> list[SCIMUserRecord]:
        return [u for u in self.users.values() if u.tenant_id == tenant_id]

    def deprovision_user(self, tenant_id: str, external_id: str) -> SCIMUserRecord | None:
        """Immediately deactivate user and strip territory assignments on SCIM offboarding."""
        key = (tenant_id, external_id)
        existing = self.users.get(key)
        if existing is None:
            return None
        existing.active = False
        existing.territories = []
        existing.updated_at = datetime.now(UTC)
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
            updated_at=datetime.now(UTC),
        )
        self.groups[key] = record
        return record

    def list_groups(self, tenant_id: str) -> list[SCIMGroupRecord]:
        return [g for g in self.groups.values() if g.tenant_id == tenant_id]

    def delete_group(self, tenant_id: str, external_id: str) -> bool:
        return self.groups.pop((tenant_id, external_id), None) is not None

    def get_user_territories(self, tenant_id: str, external_id: str) -> tuple[str, ...]:
        user = self.users.get((tenant_id, external_id))
        if user is None or not user.active:
            return ()
        return tuple(user.territories)


class PostgresSCIMStore:
    """PostgreSQL 17 RLS-scoped SCIM 2.0 store using 0001/0006 scim_* tables."""

    def __init__(self, *, engine: object | None = None, database_url: str | None = None) -> None:
        if engine is not None:
            self._engine = engine
        else:
            from sqlalchemy import create_engine

            from app.core.config import get_settings

            self._engine = create_engine(database_url or get_settings().database_url, pool_pre_ping=True)

    @staticmethod
    def _bind_tenant(conn: object, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(  # type: ignore[attr-defined]
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def upsert_user(self, tenant_id: str, payload: SCIMUserPayload) -> SCIMUserRecord:
        from sqlalchemy import text

        now = datetime.now(UTC)
        territories = list(dict.fromkeys(payload.territories)) if payload.active else []
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    INSERT INTO scim_users
                        (user_id, tenant_id, external_id, user_name, display_name, role, active, updated_at)
                    VALUES
                        (CAST(:user_id AS uuid), :tenant_id, :external_id, :user_name, :display_name, :role, :active, :updated_at)
                    ON CONFLICT (tenant_id, external_id) DO UPDATE SET
                        user_name = EXCLUDED.user_name,
                        display_name = EXCLUDED.display_name,
                        role = EXCLUDED.role,
                        active = EXCLUDED.active,
                        updated_at = EXCLUDED.updated_at
                    RETURNING user_id
                    """
                ),
                {
                    "user_id": str(uuid4()),
                    "tenant_id": tenant_id,
                    "external_id": payload.external_id,
                    "user_name": payload.user_name,
                    "display_name": payload.display_name,
                    "role": payload.role,
                    "active": payload.active,
                    "updated_at": now,
                },
            ).fetchone()
            if row is None:
                raise RuntimeError("Failed to persist SCIM user row.")
            user_id = str(row[0])
            conn.execute(
                text("DELETE FROM scim_territories WHERE tenant_id = :tenant_id AND user_id = CAST(:user_id AS uuid)"),
                {"tenant_id": tenant_id, "user_id": user_id},
            )
            for terr in territories:
                conn.execute(
                    text(
                        """
                        INSERT INTO scim_territories (assignment_id, tenant_id, user_id, territory_id, assigned_at)
                        VALUES (CAST(:assignment_id AS uuid), :tenant_id, CAST(:user_id AS uuid), :territory_id, :assigned_at)
                        ON CONFLICT (tenant_id, user_id, territory_id) DO NOTHING
                        """
                    ),
                    {
                        "assignment_id": str(uuid4()),
                        "tenant_id": tenant_id,
                        "user_id": user_id,
                        "territory_id": terr,
                        "assigned_at": now,
                    },
                )
        return SCIMUserRecord(
            user_id=user_id,
            tenant_id=tenant_id,
            external_id=payload.external_id,
            user_name=payload.user_name,
            display_name=payload.display_name,
            role=payload.role,
            active=payload.active,
            territories=territories,
            updated_at=now,
        )

    def list_users(self, tenant_id: str) -> list[SCIMUserRecord]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT user_id, tenant_id, external_id, user_name, display_name, role, active, updated_at
                    FROM scim_users WHERE tenant_id = :tenant_id ORDER BY user_name
                    """
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
            terr_rows = conn.execute(
                text("SELECT user_id, territory_id FROM scim_territories WHERE tenant_id = :tenant_id"),
                {"tenant_id": tenant_id},
            ).fetchall()
        terr_map: dict[str, list[str]] = {}
        for uid, tid in terr_rows:
            terr_map.setdefault(str(uid), []).append(str(tid))
        return [
            SCIMUserRecord(
                user_id=str(r[0]),
                tenant_id=str(r[1]),
                external_id=str(r[2]),
                user_name=str(r[3]),
                display_name=str(r[4]),
                role=r[5],
                active=bool(r[6]),
                territories=terr_map.get(str(r[0]), []),
                updated_at=r[7],
            )
            for r in rows
        ]

    def deprovision_user(self, tenant_id: str, external_id: str) -> SCIMUserRecord | None:
        from sqlalchemy import text

        now = datetime.now(UTC)
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    UPDATE scim_users SET active = FALSE, updated_at = :updated_at
                    WHERE tenant_id = :tenant_id AND external_id = :external_id
                    RETURNING user_id, user_name, display_name, role
                    """
                ),
                {"tenant_id": tenant_id, "external_id": external_id, "updated_at": now},
            ).fetchone()
            if row is None:
                return None
            user_id = str(row[0])
            conn.execute(
                text("DELETE FROM scim_territories WHERE tenant_id = :tenant_id AND user_id = CAST(:user_id AS uuid)"),
                {"tenant_id": tenant_id, "user_id": user_id},
            )
        return SCIMUserRecord(
            user_id=user_id,
            tenant_id=tenant_id,
            external_id=external_id,
            user_name=str(row[1]),
            display_name=str(row[2]),
            role=row[3],
            active=False,
            territories=[],
            updated_at=now,
        )

    def upsert_group(self, tenant_id: str, payload: SCIMGroupPayload) -> SCIMGroupRecord:
        from sqlalchemy import text

        now = datetime.now(UTC)
        members = list(dict.fromkeys(payload.member_external_ids))
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    INSERT INTO scim_groups (group_id, tenant_id, external_id, display_name, updated_at)
                    VALUES (CAST(:group_id AS uuid), :tenant_id, :external_id, :display_name, :updated_at)
                    ON CONFLICT (tenant_id, external_id) DO UPDATE SET
                        display_name = EXCLUDED.display_name,
                        updated_at = EXCLUDED.updated_at
                    RETURNING group_id
                    """
                ),
                {
                    "group_id": str(uuid4()),
                    "tenant_id": tenant_id,
                    "external_id": payload.external_id,
                    "display_name": payload.display_name,
                    "updated_at": now,
                },
            ).fetchone()
            if row is None:
                raise RuntimeError("Failed to persist SCIM group row.")
            group_id = str(row[0])
            conn.execute(
                text("DELETE FROM scim_group_members WHERE tenant_id = :tenant_id AND group_id = CAST(:group_id AS uuid)"),
                {"tenant_id": tenant_id, "group_id": group_id},
            )
            for member_ext_id in members:
                conn.execute(
                    text(
                        """
                        INSERT INTO scim_group_members (tenant_id, group_id, member_external_id, added_at)
                        VALUES (:tenant_id, CAST(:group_id AS uuid), :member_external_id, :added_at)
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    {
                        "tenant_id": tenant_id,
                        "group_id": group_id,
                        "member_external_id": member_ext_id,
                        "added_at": now,
                    },
                )
        return SCIMGroupRecord(
            group_id=group_id,
            tenant_id=tenant_id,
            external_id=payload.external_id,
            display_name=payload.display_name,
            member_external_ids=members,
            updated_at=now,
        )

    def list_groups(self, tenant_id: str) -> list[SCIMGroupRecord]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    "SELECT group_id, tenant_id, external_id, display_name, updated_at "
                    "FROM scim_groups WHERE tenant_id = :tenant_id ORDER BY display_name"
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
            mem_rows = conn.execute(
                text("SELECT group_id, member_external_id FROM scim_group_members WHERE tenant_id = :tenant_id"),
                {"tenant_id": tenant_id},
            ).fetchall()
        mem_map: dict[str, list[str]] = {}
        for gid, mid in mem_rows:
            mem_map.setdefault(str(gid), []).append(str(mid))
        return [
            SCIMGroupRecord(
                group_id=str(r[0]),
                tenant_id=str(r[1]),
                external_id=str(r[2]),
                display_name=str(r[3]),
                member_external_ids=mem_map.get(str(r[0]), []),
                updated_at=r[4],
            )
            for r in rows
        ]

    def delete_group(self, tenant_id: str, external_id: str) -> bool:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            res = conn.execute(
                text("DELETE FROM scim_groups WHERE tenant_id = :tenant_id AND external_id = :external_id"),
                {"tenant_id": tenant_id, "external_id": external_id},
            )
            return bool(res.rowcount and res.rowcount > 0)

    def get_user_territories(self, tenant_id: str, external_id: str) -> tuple[str, ...]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT t.territory_id
                    FROM scim_territories t
                    JOIN scim_users u ON u.user_id = t.user_id AND u.tenant_id = t.tenant_id
                    WHERE u.tenant_id = :tenant_id AND u.external_id = :external_id AND u.active = TRUE
                    ORDER BY t.territory_id
                    """
                ),
                {"tenant_id": tenant_id, "external_id": external_id},
            ).fetchall()
        return tuple(str(r[0]) for r in rows)
