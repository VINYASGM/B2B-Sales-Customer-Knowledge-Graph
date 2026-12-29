"""Domain 10 & FR-A6: Live brief snapshots and cross-functional handoff notes."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import uuid4

from pydantic import Field

from app.graph.contracts import AccountRecord, CamelModel

_MENTION_RE = re.compile(r"@([A-Za-z0-9][A-Za-z0-9._-]{0,40})")


class BriefSnapshot(CamelModel):
    snapshot_id: str
    tenant_id: str
    account_id: str
    account_name: str
    resolution_version: int
    summary: str
    claim_count: int
    active_fire_open: bool
    snapshot_sha256: str
    created_by: str
    created_at: str
    expires_at: str | None = None
    epistemic: Literal["SNAPSHOT_POINT_IN_TIME"] = "SNAPSHOT_POINT_IN_TIME"


class AccountNote(CamelModel):
    note_id: str
    tenant_id: str
    account_id: str
    author_id: str
    body: str = Field(min_length=1, max_length=4000)
    mentions: list[str]
    created_at: str
    epistemic: Literal["INTERNAL_NOTE"] = "INTERNAL_NOTE"


def create_brief_snapshot(
    account: AccountRecord,
    *,
    created_by: str,
    summary: str,
    ttl_hours: int = 168,
) -> BriefSnapshot:
    if not summary.strip():
        raise ValueError("Snapshot summary must be non-empty.")
    now = datetime.now(UTC)
    expires = (now + timedelta(hours=max(1, ttl_hours))).isoformat()
    digest_payload = json.dumps(
        {
            "account_id": account.id,
            "resolution_version": account.contested_cluster.resolution_version,
            "claims": [c.id for c in account.claims],
            "active_fire": account.active_fire.has_fire,
            "summary": summary.strip(),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    sha = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()
    return BriefSnapshot(
        snapshot_id=f"snap-{uuid4().hex[:12]}",
        tenant_id=account.tenant_id,
        account_id=account.id,
        account_name=account.name,
        resolution_version=account.contested_cluster.resolution_version,
        summary=summary.strip(),
        claim_count=len(account.claims),
        active_fire_open=account.active_fire.has_fire,
        snapshot_sha256=sha,
        created_by=created_by.strip() or "unknown",
        created_at=now.isoformat(),
        expires_at=expires,
    )


def create_account_note(
    *,
    tenant_id: str,
    account_id: str,
    author_id: str,
    body: str,
) -> AccountNote:
    cleaned = body.strip()
    if not cleaned:
        raise ValueError("Note body must be non-empty.")
    mentions = list(dict.fromkeys(m.lower() for m in _MENTION_RE.findall(cleaned)))
    return AccountNote(
        note_id=f"note-{uuid4().hex[:12]}",
        tenant_id=tenant_id,
        account_id=account_id,
        author_id=author_id.strip() or "unknown",
        body=cleaned,
        mentions=mentions,
        created_at=datetime.now(UTC).isoformat(),
    )


class InMemoryCollaborationStore:
    def __init__(self) -> None:
        self._snapshots: list[BriefSnapshot] = []
        self._notes: list[AccountNote] = []

    def save_snapshot(self, snapshot: BriefSnapshot) -> BriefSnapshot:
        self._snapshots.append(snapshot)
        return snapshot

    def list_snapshots(self, tenant_id: str, account_id: str) -> list[BriefSnapshot]:
        items = [
            s for s in self._snapshots if s.tenant_id == tenant_id and s.account_id == account_id
        ]
        items.sort(key=lambda s: s.created_at, reverse=True)
        return items

    def save_note(self, note: AccountNote) -> AccountNote:
        self._notes.append(note)
        return note

    def list_notes(self, tenant_id: str, account_id: str) -> list[AccountNote]:
        items = [n for n in self._notes if n.tenant_id == tenant_id and n.account_id == account_id]
        items.sort(key=lambda n: n.created_at, reverse=True)
        return items


class PostgresCollaborationStore:
    """PostgreSQL 17 RLS-scoped store backed by ckg_brief_snapshots and ckg_account_notes."""

    def __init__(self, *, engine: Any) -> None:
        self._engine = engine

    @staticmethod
    def _bind_tenant(conn: Any, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def save_snapshot(self, snapshot: BriefSnapshot) -> BriefSnapshot:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, snapshot.tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_brief_snapshots (
                        tenant_id, snapshot_id, account_id, resolution_version, payload, expires_at
                    )
                    VALUES (
                        :tenant_id, :snapshot_id, :account_id, :resolution_version,
                        CAST(:payload AS jsonb), :expires_at
                    )
                    """
                ),
                {
                    "tenant_id": snapshot.tenant_id,
                    "snapshot_id": snapshot.snapshot_id,
                    "account_id": snapshot.account_id,
                    "resolution_version": snapshot.resolution_version,
                    "payload": snapshot.model_dump_json(by_alias=False),
                    "expires_at": snapshot.expires_at,
                },
            )
        return snapshot

    def list_snapshots(self, tenant_id: str, account_id: str) -> list[BriefSnapshot]:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT payload FROM ckg_brief_snapshots
                    WHERE tenant_id = :tenant_id AND account_id = :account_id
                    ORDER BY created_at DESC
                    """
                ),
                {"tenant_id": tenant_id, "account_id": account_id},
            ).fetchall()
        return [
            BriefSnapshot.model_validate(json.loads(r[0]) if isinstance(r[0], str) else r[0])
            for r in rows
        ]

    def save_note(self, note: AccountNote) -> AccountNote:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, note.tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_account_notes (
                        tenant_id, note_id, account_id, author_id, payload
                    )
                    VALUES (
                        :tenant_id, :note_id, :account_id, :author_id, CAST(:payload AS jsonb)
                    )
                    """
                ),
                {
                    "tenant_id": note.tenant_id,
                    "note_id": note.note_id,
                    "account_id": note.account_id,
                    "author_id": note.author_id,
                    "payload": note.model_dump_json(by_alias=False),
                },
            )
        return note

    def list_notes(self, tenant_id: str, account_id: str) -> list[AccountNote]:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT payload FROM ckg_account_notes
                    WHERE tenant_id = :tenant_id AND account_id = :account_id
                    ORDER BY created_at DESC
                    """
                ),
                {"tenant_id": tenant_id, "account_id": account_id},
            ).fetchall()
        return [
            AccountNote.model_validate(json.loads(r[0]) if isinstance(r[0], str) else r[0])
            for r in rows
        ]
