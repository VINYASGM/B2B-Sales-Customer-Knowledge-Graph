"""Structured JSON logging and hash-chained, pseudonymous security_audit_logs writer."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings

GENESIS_HASH = "0" * 64


def configure_structlog(level: int = logging.INFO) -> None:
    """Configure structlog to emit single-line JSON to stdout for SIEM forwarding."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def pseudonymize_identifier(raw_identifier: str, secret: str | None = None) -> str:
    """Return a deterministic 64-char HMAC-SHA256 pseudonym so audit logs store zero raw PII."""
    hmac_secret = secret or get_settings().audit_hmac_secret
    return hmac.new(
        hmac_secret.encode("utf-8"),
        raw_identifier.strip().lower().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def compute_audit_row_hash(
    *,
    prev_hash: str,
    tenant_id: str,
    actor_pseudonym: str,
    action: str,
    resource_type: str,
    resource_pseudonym: str,
    outcome: str,
    metadata: dict[str, Any],
    created_at_iso: str,
) -> str:
    """Compute SHA-256 chain hash over canonical audit row fields."""
    payload = json.dumps(
        {
            "prev_hash": prev_hash,
            "tenant_id": tenant_id,
            "actor_pseudonym": actor_pseudonym,
            "action": action,
            "resource_type": resource_type,
            "resource_pseudonym": resource_pseudonym,
            "outcome": outcome,
            "metadata": metadata,
            "created_at": created_at_iso,
        },
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class AuditEvent:
    audit_id: str
    tenant_id: str
    actor_pseudonym: str
    action: str
    resource_type: str
    resource_pseudonym: str
    outcome: str
    metadata: dict[str, Any]
    prev_hash: str
    row_hash: str
    created_at: datetime


@dataclass
class InMemoryAuditChain:
    """In-memory per-tenant hash chain for unit tests and local verification."""

    events: list[AuditEvent] = field(default_factory=list)
    _last_hash_by_tenant: dict[str, str] = field(default_factory=dict)

    def append(
        self,
        *,
        tenant_id: str,
        actor_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        outcome: str = "success",
        metadata: dict[str, Any] | None = None,
        hmac_secret: str | None = None,
    ) -> AuditEvent:
        now = datetime.now(timezone.utc)
        prev_hash = self._last_hash_by_tenant.get(tenant_id, GENESIS_HASH)
        actor_pseudo = pseudonymize_identifier(actor_id, hmac_secret)
        res_pseudo = pseudonymize_identifier(resource_id, hmac_secret)
        safe_meta = _strip_pii_keys(metadata or {})
        row_hash = compute_audit_row_hash(
            prev_hash=prev_hash,
            tenant_id=tenant_id,
            actor_pseudonym=actor_pseudo,
            action=action,
            resource_type=resource_type,
            resource_pseudonym=res_pseudo,
            outcome=outcome,
            metadata=safe_meta,
            created_at_iso=now.isoformat(),
        )
        event = AuditEvent(
            audit_id=str(uuid4()),
            tenant_id=tenant_id,
            actor_pseudonym=actor_pseudo,
            action=action,
            resource_type=resource_type,
            resource_pseudonym=res_pseudo,
            outcome=outcome,
            metadata=safe_meta,
            prev_hash=prev_hash,
            row_hash=row_hash,
            created_at=now,
        )
        self.events.append(event)
        self._last_hash_by_tenant[tenant_id] = row_hash
        return event

    def verify_chain(self, tenant_id: str) -> bool:
        expected_prev = GENESIS_HASH
        for ev in self.events:
            if ev.tenant_id != tenant_id:
                continue
            if ev.prev_hash != expected_prev:
                return False
            recomputed = compute_audit_row_hash(
                prev_hash=ev.prev_hash,
                tenant_id=ev.tenant_id,
                actor_pseudonym=ev.actor_pseudonym,
                action=ev.action,
                resource_type=ev.resource_type,
                resource_pseudonym=ev.resource_pseudonym,
                outcome=ev.outcome,
                metadata=ev.metadata,
                created_at_iso=ev.created_at.isoformat(),
            )
            if recomputed != ev.row_hash:
                return False
            expected_prev = ev.row_hash
        return True


_FORBIDDEN_PII_KEYS = frozenset({"email", "phone", "mobile", "pan", "name", "address"})


def _strip_pii_keys(metadata: dict[str, Any]) -> dict[str, Any]:
    """Defense-in-depth: redact any accidental raw PII keys from audit metadata."""
    cleaned: dict[str, Any] = {}
    for k, v in metadata.items():
        if k.lower() in _FORBIDDEN_PII_KEYS:
            cleaned[k] = "[REDACTED]"
        else:
            cleaned[k] = v
    return cleaned


class AuditLogger:
    """Writes structured logs to stdout and INSERT-only hash-chained rows to security_audit_logs."""

    def __init__(self, hmac_secret: str | None = None) -> None:
        self._log = structlog.get_logger("ckg.security_audit")
        self._hmac_secret = hmac_secret

    async def write_event(
        self,
        session: AsyncSession,
        *,
        tenant_id: str,
        actor_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        outcome: str = "success",
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        now = datetime.now(timezone.utc)
        actor_pseudo = pseudonymize_identifier(actor_id, self._hmac_secret)
        res_pseudo = pseudonymize_identifier(resource_id, self._hmac_secret)
        safe_meta = _strip_pii_keys(metadata or {})

        prev_res = await session.execute(
            text(
                """
                SELECT row_hash
                FROM security_audit_logs
                WHERE tenant_id = :tenant_id
                ORDER BY created_at DESC
                LIMIT 1
                """
            ),
            {"tenant_id": tenant_id},
        )
        prev_hash = prev_res.scalar_one_or_none() or GENESIS_HASH

        row_hash = compute_audit_row_hash(
            prev_hash=prev_hash,
            tenant_id=tenant_id,
            actor_pseudonym=actor_pseudo,
            action=action,
            resource_type=resource_type,
            resource_pseudonym=res_pseudo,
            outcome=outcome,
            metadata=safe_meta,
            created_at_iso=now.isoformat(),
        )
        audit_id = str(uuid4())

        await session.execute(
            text(
                """
                INSERT INTO security_audit_logs (
                    audit_id, tenant_id, actor_pseudonym, action, resource_type,
                    resource_pseudonym, outcome, metadata, prev_hash, row_hash, created_at
                ) VALUES (
                    CAST(:audit_id AS uuid), :tenant_id, :actor_pseudonym, :action, :resource_type,
                    :resource_pseudonym, :outcome, CAST(:metadata AS jsonb), :prev_hash, :row_hash, :created_at
                )
                """
            ),
            {
                "audit_id": audit_id,
                "tenant_id": tenant_id,
                "actor_pseudonym": actor_pseudo,
                "action": action,
                "resource_type": resource_type,
                "resource_pseudonym": res_pseudo,
                "outcome": outcome,
                "metadata": json.dumps(safe_meta, separators=(",", ":"), sort_keys=True),
                "prev_hash": prev_hash,
                "row_hash": row_hash,
                "created_at": now,
            },
        )

        self._log.info(
            "security_audit_event",
            audit_id=audit_id,
            tenant_id=tenant_id,
            actor_pseudonym=actor_pseudo,
            action=action,
            resource_type=resource_type,
            resource_pseudonym=res_pseudo,
            outcome=outcome,
        )

        return AuditEvent(
            audit_id=audit_id,
            tenant_id=tenant_id,
            actor_pseudonym=actor_pseudo,
            action=action,
            resource_type=resource_type,
            resource_pseudonym=res_pseudo,
            outcome=outcome,
            metadata=safe_meta,
            prev_hash=prev_hash,
            row_hash=row_hash,
            created_at=now,
        )
