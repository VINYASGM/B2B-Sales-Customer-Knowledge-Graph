"""Phase B1 RED tests: PostgresSuppressionStore, 0006 migration, and <2% bounce gate in LeadDiscovery."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Self
from unittest.mock import MagicMock

from app.compliance.suppression import (
    MAX_HARD_BOUNCE_RATE,
    UnifiedSuppressionStore,
    hash_identifier,
)
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    ContestedClusterInfo,
    DraftOutreach,
    HierarchyInfo,
    Stakeholder,
)
from app.workflows.lead_discovery import LeadDiscoveryWorkflow

API_DIR = Path(__file__).resolve().parents[2]
MIG_0006 = API_DIR / "alembic" / "versions" / "0006_compliance_and_scim_tables.py"


def _sample_account_with_contacts() -> AccountRecord:
    return AccountRecord(
        id="acc-bounce-1",
        name="Apex Motion Pvt Ltd",
        industry="Robotics & Automation",
        region="Pune",
        owner="Rohan",
        arr_inr_lakhs=40.0,
        hierarchy=HierarchyInfo(
            commercial_group="Apex Group",
            legal_entity="Apex Motion Pvt Ltd",
            pan="AABCA1234K",
            gstin="27AABCA1234K1Z5",
            site_name="Pune Plant",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        stakeholders=[
            Stakeholder(
                id="s1",
                name="Amit Shah",
                role="VP Eng",
                department="Engineering",
                email="risky@apex.in",
                last_verified_at="2026-12-01",
                consent_tag="section_3c_ii",
                provenance_id="p1",
            ),
            Stakeholder(
                id="s2",
                name="Neha Rao",
                role="Head Procurement",
                department="Procurement",
                email="clean@apex.in",
                last_verified_at="2026-12-01",
                consent_tag="section_3c_ii",
                provenance_id="p1",
            ),
        ],
        draft_outreach=DraftOutreach(subject="Hi", body="Body", target_stakeholder_id="s1"),
    )


def test_migration_0006_extends_compliance_scim_llm_and_cursors_with_rls() -> None:
    assert MIG_0006.exists(), "0006_compliance_and_scim_tables.py missing"
    spec = importlib.util.spec_from_file_location("mig_0006", MIG_0006)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.down_revision == "0005_match_snapshots"

    executed: list[str] = []
    mod.op.execute = lambda sql: executed.append(str(sql))  # type: ignore[method-assign]
    mod.upgrade()
    joined = "\n".join(executed)
    for table in ("scim_group_members", "llm_spend_ledger", "connector_sync_cursors"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in joined
        assert f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY" in joined
        assert f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY" in joined
    assert "identifier_type" in joined
    assert "ckg_app" in joined


def test_postgres_suppression_store_binds_rls_and_persists_entries() -> None:
    from app.compliance.suppression import PostgresSuppressionStore

    executed: list[tuple[str, dict[str, object]]] = []

    class _FakeResult:
        def __init__(self, row: tuple[object, ...] | None = None) -> None:
            self._row = row

        def fetchone(self) -> tuple[object, ...] | None:
            return self._row

    class _FakeConn:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, stmt: object, params: dict[str, object] | None = None) -> _FakeResult:
            sql = str(stmt)
            executed.append((sql, dict(params or {})))
            if "FROM suppression_tombstones" in sql:
                return _FakeResult((1,))
            return _FakeResult(None)

    class _FakeEngine:
        def begin(self) -> _FakeConn:
            return _FakeConn()

        def connect(self) -> _FakeConn:
            return _FakeConn()

    store = PostgresSuppressionStore(engine=_FakeEngine())  # type: ignore[arg-type]
    entry = store.suppress(
        tenant_id="tenant-pg-1",
        identifier="OptOut@Buyer.IN",
        identifier_type="email",
        channel="email",
        source="bounce_hard",
    )
    expected_hash = hash_identifier("optout@buyer.in", "email")
    assert entry.identifier_hash == expected_hash
    assert any("app.current_tenant_id" in sql for sql, _ in executed)
    assert any("INSERT INTO global_suppressions" in sql for sql, _ in executed)
    assert store.is_suppressed(
        tenant_id="tenant-pg-1",
        identifier="optout@buyer.in",
        identifier_type="email",
        channel="email",
    ) is True


def test_lead_discovery_enforces_hard_bounce_gate_under_2_percent() -> None:
    store = UnifiedSuppressionStore()
    account = _sample_account_with_contacts()
    workflow = LeadDiscoveryWorkflow(suppression_store=store)

    blocked = workflow.discover(
        accounts=[account],
        tenant_id="tenant-1",
        bounce_probability_by_email={"risky@apex.in": 0.06, "clean@apex.in": 0.005},
    )
    assert blocked.bounce_gate_blocked is True
    assert blocked.predicted_bounce_rate >= MAX_HARD_BOUNCE_RATE
    assert blocked.candidates == []
    assert "2.00%" in (blocked.bounce_gate_reason or "")

    allowed = workflow.discover(
        accounts=[account],
        tenant_id="tenant-1",
        bounce_probability_by_email={"risky@apex.in": 0.01, "clean@apex.in": 0.005},
    )
    assert allowed.bounce_gate_blocked is False
    assert allowed.predicted_bounce_rate < MAX_HARD_BOUNCE_RATE
    assert len(allowed.candidates) == 2
    assert MagicMock is not None
