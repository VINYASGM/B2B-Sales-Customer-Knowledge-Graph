"""Phase G4 TDD tests: real Postgres PII purge on DPDP erasure inside one transaction."""
from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Self

import pytest

from app.compliance.dpdp import ComplianceViolationError, PostgresDPDPStore
from app.compliance.suppression import UnifiedSuppressionStore, hash_identifier


class _FakeResult:
    def __init__(self, row: tuple[object, ...] | None = None, rows: Sequence[tuple[object, ...]] | None = None) -> None:
        self._row = row
        self._rows = list(rows) if rows is not None else []

    def fetchone(self) -> tuple[object, ...] | None:
        return self._row

    def fetchall(self) -> list[tuple[object, ...]]:
        return self._rows


class _FakeTxConn:
    def __init__(self, engine: _FakeErasureEngine) -> None:
        self._engine = engine

    def execute(self, stmt: object, params: dict[str, object] | None = None) -> _FakeResult:
        sql = str(stmt)
        p = dict(params or {})
        self._engine.executed.append((self._engine.tx_count, sql, p))

        if "FROM erasure_jobs" in sql:
            job = self._engine.jobs.get((str(p["tenant_id"]), str(p["job_id"])))
            return _FakeResult(row=job)
        if "UPDATE erasure_jobs SET status = 'completed'" in sql:
            key = (str(p["tenant_id"]), str(p["job_id"]))
            old = self._engine.jobs[key]
            self._engine.jobs[key] = (old[0], old[1], old[2], old[3], "completed", old[5], old[6], p["now"])
            return _FakeResult()
        if "INSERT INTO suppression_tombstones" in sql:
            self._engine.tombstones.append((str(p["tenant_id"]), str(p["identifier_hash"]), str(p["identifier_type"])))
            return _FakeResult()
        if "SELECT contact_id, primary_email, primary_phone FROM contacts" in sql:
            tenant = str(p["tenant_id"])
            rows = [
                (cid, rec["primary_email"], rec["primary_phone"])
                for (t, cid), rec in self._engine.contacts.items()
                if t == tenant and rec["erased_at"] is None
            ]
            return _FakeResult(rows=rows)
        if "UPDATE contacts" in sql:
            key = (str(p["tenant_id"]), str(p["contact_id"]))
            rec = self._engine.contacts[key]
            rec["canonical_name"] = p["erased_name"]
            rec["primary_email"] = None
            rec["primary_phone"] = None
            rec["erased_at"] = p["now"]
            return _FakeResult()
        if "SELECT account_id, payload FROM ckg_account_projections" in sql:
            tenant = str(p["tenant_id"])
            rows = [
                (aid, payload)
                for (t, aid), payload in self._engine.projections.items()
                if t == tenant
            ]
            return _FakeResult(rows=rows)
        if "UPDATE ckg_account_projections" in sql:
            key = (str(p["tenant_id"]), str(p["account_id"]))
            self._engine.projections[key] = json.loads(str(p["payload"]))
            return _FakeResult()
        return _FakeResult()


class _FakeTxCtx:
    def __init__(self, engine: _FakeErasureEngine) -> None:
        self._engine = engine

    def __enter__(self) -> _FakeTxConn:
        self._engine.tx_count += 1
        return _FakeTxConn(self._engine)

    def __exit__(self, *args: object) -> None:
        return None


class _FakeErasureEngine:
    def __init__(self) -> None:
        self.tx_count = 0
        self.executed: list[tuple[int, str, dict[str, object]]] = []
        self.jobs: dict[tuple[str, str], tuple[object, ...]] = {}
        self.contacts: dict[tuple[str, str], dict[str, object]] = {}
        self.projections: dict[tuple[str, str], dict[str, object]] = {}
        self.tombstones: list[tuple[str, str, str]] = []

    def begin(self) -> Self | _FakeTxCtx:
        return _FakeTxCtx(self)


def test_postgres_dpdp_execute_erasure_purges_contacts_and_projections_atomically() -> None:
    email = "priya.nair@acme.in"
    other_email = "rohan@acme.in"
    sent_at = datetime(2026, 12, 20, 0, 0, tzinfo=UTC)
    exec_after = sent_at + timedelta(hours=48)
    now = exec_after + timedelta(hours=1)
    target_hash = hash_identifier(email, "email")

    engine = _FakeErasureEngine()
    engine.jobs[("tenant-a", "job-1")] = (
        "job-1",
        "tenant-a",
        target_hash,
        "email",
        "scheduled_notice",
        sent_at,
        exec_after,
        None,
    )
    engine.contacts[("tenant-a", "11111111-aaaa-bbbb-cccc-000000000001")] = {
        "canonical_name": "Priya Nair",
        "primary_email": email,
        "primary_phone": "+919822011223",
        "erased_at": None,
    }
    engine.contacts[("tenant-a", "22222222-aaaa-bbbb-cccc-000000000002")] = {
        "canonical_name": "Rohan Kulkarni",
        "primary_email": other_email,
        "primary_phone": "+919822099999",
        "erased_at": None,
    }
    engine.contacts[("tenant-b", "33333333-aaaa-bbbb-cccc-000000000003")] = {
        "canonical_name": "Priya CrossTenant",
        "primary_email": email,
        "primary_phone": "+919822000000",
        "erased_at": None,
    }
    engine.projections[("tenant-a", "acc-1")] = {
        "id": "acc-1",
        "name": "Acme",
        "stakeholders": [
            {"id": "stk-12345678", "name": "Priya Nair", "email": email, "phone": "+919822011223", "suppressed": False},
            {"id": "stk-87654321", "name": "Rohan Kulkarni", "email": other_email, "phone": "+919822099999", "suppressed": False},
        ],
    }

    store = PostgresDPDPStore(engine=engine)
    sup = UnifiedSuppressionStore()
    job = store.execute_erasure(
        tenant_id="tenant-a",
        job_id="job-1",
        principal_identifier=email,
        suppression_store=sup,
        now=now,
    )

    assert job is not None and job.status == "completed"
    # Single tenant-scoped transaction for tombstone + contact purge + projection strip
    assert engine.tx_count == 1
    assert engine.tombstones == [("tenant-a", target_hash, "email")]

    # Matching contact pseudonymized; other contact and cross-tenant contact untouched
    erased_c = engine.contacts[("tenant-a", "11111111-aaaa-bbbb-cccc-000000000001")]
    assert erased_c["canonical_name"] == "[ERASED:11111111]"
    assert erased_c["primary_email"] is None
    assert erased_c["primary_phone"] is None
    assert erased_c["erased_at"] == now

    untouched_c = engine.contacts[("tenant-a", "22222222-aaaa-bbbb-cccc-000000000002")]
    assert untouched_c["canonical_name"] == "Rohan Kulkarni"
    assert untouched_c["primary_email"] == other_email

    cross_c = engine.contacts[("tenant-b", "33333333-aaaa-bbbb-cccc-000000000003")]
    assert cross_c["canonical_name"] == "Priya CrossTenant"

    # Matching stakeholder PII stripped in ckg_account_projections JSONB; non-matching preserved
    proj_stks = engine.projections[("tenant-a", "acc-1")]["stakeholders"]
    assert isinstance(proj_stks, list)
    assert proj_stks[0]["name"] == "[ERASED:stk-1234]"
    assert proj_stks[0]["email"] == ""
    assert proj_stks[0]["phone"] is None
    assert proj_stks[0]["suppressed"] is True
    assert proj_stks[1]["email"] == other_email
    assert proj_stks[1]["suppressed"] is False


def test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier() -> None:
    sent_at = datetime(2026, 12, 20, 0, 0, tzinfo=UTC)
    exec_after = sent_at + timedelta(hours=48)
    engine = _FakeErasureEngine()
    engine.jobs[("tenant-a", "job-2")] = (
        "job-2",
        "tenant-a",
        hash_identifier("right@acme.in", "email"),
        "email",
        "scheduled_notice",
        sent_at,
        exec_after,
        None,
    )
    store = PostgresDPDPStore(engine=engine)
    with pytest.raises(ComplianceViolationError, match="does not match"):
        store.execute_erasure(
            tenant_id="tenant-a",
            job_id="job-2",
            principal_identifier="wrong@acme.in",
            suppression_store=UnifiedSuppressionStore(),
            now=exec_after + timedelta(hours=1),
        )
    assert engine.tombstones == []
