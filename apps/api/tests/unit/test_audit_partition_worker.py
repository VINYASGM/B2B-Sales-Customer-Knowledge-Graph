"""Phase B4 RED tests: automated monthly audit log partition creation & 365-day retention."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.workers.tasks import TASK_HANDLERS, TASK_NAMES


@pytest.mark.asyncio
async def test_maintain_audit_partitions_creates_next_and_archives_expired() -> None:
    assert "maintain_audit_partitions" in TASK_NAMES
    task_name = TASK_NAMES["maintain_audit_partitions"]
    handler = TASK_HANDLERS[task_name]

    created_months: list[str] = []
    archived: list[str] = []
    dropped: list[str] = []

    existing_partitions = [
        "security_audit_logs_2025_06",  # > 365 days old as of 2026-12-28
        "security_audit_logs_2026_02",  # within 365 days
        "security_audit_logs_default",  # never drop default partition
        "security_audit_logs_bad;DROP",  # never drop invalid identifier
    ]

    async def _ensure(month_iso: str) -> str:
        created_months.append(month_iso)
        return f"security_audit_logs_{month_iso[:7].replace('-', '_')}"

    async def _list() -> list[str]:
        return existing_partitions

    async def _archive(name: str) -> None:
        archived.append(name)

    async def _drop(name: str) -> None:
        dropped.append(name)

    result = await handler(
        reference_date=datetime(2026, 12, 28, tzinfo=UTC),
        retention_days=365,
        ensure_partition=_ensure,
        list_partitions=_list,
        archive_partition=_archive,
        drop_partition=_drop,
    )
    assert "2026-12-01" in created_months
    assert "2027-01-01" in created_months
    assert archived == ["security_audit_logs_2025_06"]
    assert dropped == ["security_audit_logs_2025_06"]
    assert result["dropped_partitions"] == ["security_audit_logs_2025_06"]
