"""FR-H4: Preview-gated, hash-bound connector write-back planner & approval gate."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

import httpx
from pydantic import Field

from app.graph.contracts import AccountRecord, CamelModel

WriteBackTarget = Literal["salesforce", "hubspot", "zoho_crm", "tally_prime", "zendesk", "shopify"]
WriteBackStatus = Literal["previewed", "approved", "blocked", "executed"]
WriteBackMode = Literal["replay", "live"]


class WriteBackFieldDiff(CamelModel):
    field: str = Field(min_length=1, max_length=120)
    before: str | None = None
    after: str | None = None
    allow_clear: bool = False


class WriteBackPlan(CamelModel):
    plan_id: str
    tenant_id: str
    target_system: WriteBackTarget
    account_id: str
    diffs: list[WriteBackFieldDiff]
    plan_sha256: str
    status: WriteBackStatus
    blocked_reasons: list[str]
    resolution_version: int
    created_at: str
    approved_by: str | None = None
    approved_at: str | None = None
    execution_mode: WriteBackMode | None = None
    executed_at: str | None = None
    remote_id: str | None = None


def _compute_plan_sha256(
    *,
    tenant_id: str,
    target_system: WriteBackTarget,
    account_id: str,
    resolution_version: int,
    diffs: Sequence[WriteBackFieldDiff],
) -> str:
    canonical = json.dumps(
        {
            "tenant_id": tenant_id,
            "target_system": target_system,
            "account_id": account_id,
            "resolution_version": resolution_version,
            "diffs": sorted(
                [d.model_dump(by_alias=False) for d in diffs],
                key=lambda item: str(item["field"]),
            ),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_writeback_plan(
    *,
    account: AccountRecord,
    target_system: WriteBackTarget,
    diffs: Sequence[WriteBackFieldDiff],
) -> WriteBackPlan:
    """Build a fail-closed preview plan before any external CRM/ERP write-back."""
    if not diffs:
        raise ValueError("Write-back preview requires at least one field diff.")

    blocked_reasons: list[str] = []
    if account.active_fire.has_fire:
        ticket = account.active_fire.ticket_id or "open P1"
        blocked_reasons.append(f"Active operational fire open ({ticket}).")
    if account.contested_cluster.is_contested:
        blocked_reasons.append("Account cluster is under contested resolution review.")

    suppressed_emails = {
        s.email.strip().lower() for s in account.stakeholders if s.suppressed and s.email.strip()
    }
    for diff in diffs:
        before_val = (diff.before or "").strip()
        after_val = (diff.after or "").strip()
        if before_val and not after_val and not diff.allow_clear:
            blocked_reasons.append(
                f"Ghost erasure guard: clearing non-empty field '{diff.field}' requires allow_clear=true."
            )
        if after_val and after_val.lower() in suppressed_emails:
            blocked_reasons.append(
                f"DPDP suppression guard: field '{diff.field}' references a suppressed contact."
            )

    resolution_version = account.contested_cluster.resolution_version
    plan_sha256 = _compute_plan_sha256(
        tenant_id=account.tenant_id,
        target_system=target_system,
        account_id=account.id,
        resolution_version=resolution_version,
        diffs=diffs,
    )
    return WriteBackPlan(
        plan_id=f"wb-{uuid4().hex[:12]}",
        tenant_id=account.tenant_id,
        target_system=target_system,
        account_id=account.id,
        diffs=list(diffs),
        plan_sha256=plan_sha256,
        status="blocked" if blocked_reasons else "previewed",
        blocked_reasons=blocked_reasons,
        resolution_version=resolution_version,
        created_at=datetime.now(UTC).isoformat(),
    )


def approve_writeback_plan(
    plan: WriteBackPlan,
    *,
    approver_id: str,
    expected_sha256: str,
    current_resolution_version: int,
) -> WriteBackPlan:
    """Bind human steward approval to exact preview hash and resolution_version."""
    if not approver_id.strip():
        raise ValueError("approver_id must be non-empty.")
    if plan.status == "blocked":
        reasons = "; ".join(plan.blocked_reasons) or "safety guard active"
        raise PermissionError(f"Write-back plan is blocked and cannot be approved: {reasons}")
    if expected_sha256 != plan.plan_sha256:
        raise ValueError("Preview sha256 mismatch; regenerate preview before approving.")
    if current_resolution_version != plan.resolution_version:
        raise ValueError(
            "Entity resolution_version changed since preview; regenerate preview before approving."
        )
    return plan.model_copy(
        update={
            "status": "approved",
            "approved_by": approver_id.strip(),
            "approved_at": datetime.now(UTC).isoformat(),
        }
    )


def execute_writeback_plan(
    plan: WriteBackPlan,
    *,
    account: AccountRecord,
    mode: WriteBackMode = "replay",
    endpoint_url: str | None = None,
    api_token: str | None = None,
    transport: httpx.BaseTransport | None = None,
    timeout_seconds: float = 15.0,
) -> WriteBackPlan:
    """Execute an approved, hash-bound write-back plan in replay (dry-run) or live HTTP mode."""
    if plan.status != "approved":
        raise PermissionError(
            f"Write-back plan must be approved before execution (status={plan.status})."
        )
    if account.active_fire.has_fire:
        ticket = account.active_fire.ticket_id or "open P1"
        raise PermissionError(
            f"Execution blocked by active operational fire ({ticket})."
        )
    if account.contested_cluster.is_contested:
        raise PermissionError(
            "Execution blocked because account cluster is under contested resolution review."
        )
    if account.contested_cluster.resolution_version != plan.resolution_version:
        raise ValueError(
            "Entity resolution_version changed since approval; regenerate preview."
        )

    remote_id: str | None = f"replay-{plan.plan_id}"
    if mode == "live":
        if not endpoint_url and transport is None:
            raise ValueError(
                f"Live write-back endpoint_url is required for target '{plan.target_system}'."
            )
        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Idempotency-Key": plan.plan_sha256,
        }
        if api_token:
            headers["Authorization"] = f"Bearer {api_token}"
        payload = {
            "account_id": plan.account_id,
            "target_system": plan.target_system,
            "resolution_version": plan.resolution_version,
            "properties": {d.field: d.after for d in plan.diffs},
        }
        url = endpoint_url or f"https://{plan.target_system}.internal.invalid/writeback"
        with httpx.Client(timeout=timeout_seconds, transport=transport) as client:
            resp = client.patch(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json() if resp.content else {}
            if isinstance(data, dict) and data.get("id") is not None:
                remote_id = str(data["id"])
            else:
                remote_id = None

    return plan.model_copy(
        update={
            "status": "executed",
            "execution_mode": mode,
            "executed_at": datetime.now(UTC).isoformat(),
            "remote_id": remote_id,
        }
    )


class PostgresWriteBackStore:
    """PostgreSQL 17 RLS-scoped persistence store for ckg_writeback_plans."""

    def __init__(self, *, engine: Any) -> None:
        self._engine = engine

    @staticmethod
    def _bind_tenant(conn: Any, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def save(self, plan: WriteBackPlan) -> WriteBackPlan:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, plan.tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_writeback_plans (
                        tenant_id, plan_id, account_id, target_system,
                        status, plan_sha256, payload, updated_at
                    )
                    VALUES (
                        :tenant_id, :plan_id, :account_id, :target_system,
                        :status, :plan_sha256, CAST(:payload AS jsonb), now()
                    )
                    ON CONFLICT (tenant_id, plan_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        payload = EXCLUDED.payload,
                        updated_at = now()
                    """
                ),
                {
                    "tenant_id": plan.tenant_id,
                    "plan_id": plan.plan_id,
                    "account_id": plan.account_id,
                    "target_system": plan.target_system,
                    "status": plan.status,
                    "plan_sha256": plan.plan_sha256,
                    "payload": plan.model_dump_json(by_alias=False),
                },
            )
        return plan

    def get(self, tenant_id: str, plan_id: str) -> WriteBackPlan | None:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    SELECT payload FROM ckg_writeback_plans
                    WHERE tenant_id = :tenant_id AND plan_id = :plan_id
                    """
                ),
                {"tenant_id": tenant_id, "plan_id": plan_id},
            ).fetchone()
        if row is None:
            return None
        raw = row[0]
        return WriteBackPlan.model_validate(json.loads(raw) if isinstance(raw, str) else raw)

    def list_for_tenant(self, tenant_id: str) -> list[WriteBackPlan]:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT payload FROM ckg_writeback_plans
                    WHERE tenant_id = :tenant_id
                    ORDER BY created_at DESC
                    """
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return [
            WriteBackPlan.model_validate(json.loads(r[0]) if isinstance(r[0], str) else r[0])
            for r in rows
        ]
