"""Phase G3 TDD tests: Postgres audit partition DB callbacks and gzipped NDJSON archive."""
from __future__ import annotations

import gzip
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Self

import pytest

from app.workers.tasks import (
    build_postgres_audit_partition_callbacks,
    maintain_audit_partitions,
)


class _FakeMappings:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows

    def all(self) -> list[dict[str, object]]:
        return self._rows


class _FakeResult:
    def __init__(self, *, scalar: object = None, rows: list[dict[str, object]] | None = None) -> None:
        self._scalar = scalar
        self._rows = rows or []

    def scalar_one(self) -> object:
        return self._scalar

    def scalars(self) -> Self:
        return self

    def all(self) -> list[object]:
        return [r["child_name"] for r in self._rows if "child_name" in r]

    def mappings(self) -> _FakeMappings:
        return _FakeMappings(self._rows)


class _FakeAuditEngine:
    def __init__(self, partitions: list[str], rows_by_partition: dict[str, list[dict[str, object]]]) -> None:
        self.partitions = list(partitions)
        self.rows_by_partition = rows_by_partition
        self.executed: list[tuple[str, dict[str, object]]] = []

    def begin(self) -> Self:
        return self

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def execute(self, stmt: object, params: dict[str, object] | None = None) -> _FakeResult:
        sql = str(stmt)
        p = dict(params or {})
        self.executed.append((sql, p))
        if "ensure_security_audit_partition" in sql:
            month_str = str(p["month_start"])
            return _FakeResult(scalar=f"security_audit_logs_{month_str[:7].replace('-', '_')}")
        if "FROM pg_inherits" in sql:
            return _FakeResult(rows=[{"child_name": name} for name in self.partitions])
        if sql.startswith("SELECT * FROM "):
            part = sql.removeprefix("SELECT * FROM ").strip()
            return _FakeResult(rows=self.rows_by_partition.get(part, []))
        return _FakeResult()


@pytest.mark.asyncio
async def test_postgres_callbacks_ensure_list_archive_gzip_and_drop(tmp_path: Path) -> None:
    archive_dir = tmp_path / "audit-archive"
    engine = _FakeAuditEngine(
        partitions=[
            "security_audit_logs_2025_06",
            "security_audit_logs_2026_12",
            "security_audit_logs_default",
        ],
        rows_by_partition={
            "security_audit_logs_2025_06": [
                {
                    "audit_id": "a1",
                    "tenant_id": "t1",
                    "action": "login",
                    "created_at": datetime(2025, 6, 15, 8, 0, tzinfo=UTC),
                },
                {"audit_id": "a2", "tenant_id": "t1", "action": "read", "created_at": "2025-06-20T09:00:00Z"},
            ]
        },
    )

    ensure_cb, list_cb, archive_cb, drop_cb = build_postgres_audit_partition_callbacks(
        engine=engine,
        archive_dir=archive_dir,
    )

    result = await maintain_audit_partitions(
        reference_date=datetime(2026, 12, 28, tzinfo=UTC),
        retention_days=365,
        ensure_partition=ensure_cb,
        list_partitions=list_cb,
        archive_partition=archive_cb,
        drop_partition=drop_cb,
    )

    assert result["created_partitions"] == [
        "security_audit_logs_2026_12",
        "security_audit_logs_2027_01",
    ]
    assert result["archived_partitions"] == ["security_audit_logs_2025_06"]
    assert result["dropped_partitions"] == ["security_audit_logs_2025_06"]

    archive_file = archive_dir / "security_audit_logs_2025_06.ndjson.gz"
    assert archive_file.exists()
    with gzip.open(archive_file, "rt", encoding="utf-8") as fh:
        lines = [json.loads(line) for line in fh if line.strip()]
    assert [row["audit_id"] for row in lines] == ["a1", "a2"]

    assert any("DROP TABLE IF EXISTS security_audit_logs_2025_06" in sql for sql, _ in engine.executed)
    assert not any("DROP TABLE IF EXISTS security_audit_logs_default" in sql for sql, _ in engine.executed)


@pytest.mark.asyncio
async def test_postgres_callbacks_reject_invalid_partition_names(tmp_path: Path) -> None:
    engine = _FakeAuditEngine(partitions=[], rows_by_partition={})
    _, _, archive_cb, drop_cb = build_postgres_audit_partition_callbacks(
        engine=engine,
        archive_dir=tmp_path / "archive",
    )

    for bad_name in (
        "security_audit_logs_default",
        "security_audit_logs_2025_13",
        "security_audit_logs_2025_06; DROP TABLE users",
        "../etc/passwd",
    ):
        with pytest.raises(ValueError, match="Invalid audit partition name"):
            await archive_cb(bad_name)
        with pytest.raises(ValueError, match="Invalid audit partition name"):
            await drop_cb(bad_name)
