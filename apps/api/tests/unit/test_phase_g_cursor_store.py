"""Phase G2 TDD tests: PostgresCursorStore, cursor-based skipping, and periodic connector sync."""
from __future__ import annotations

from typing import Self
from unittest.mock import MagicMock

import pytest

from app.ingestion.connectors import CursorStore, PostgresCursorStore
from app.workers.tasks import (
    TASK_SYNC_CONNECTOR,
    build_procrastinate_app,
    sync_connector,
)


class _FakeResult:
    def __init__(self, row: tuple[object, ...] | None = None) -> None:
        self._row = row

    def fetchone(self) -> tuple[object, ...] | None:
        return self._row


class _FakeEngine:
    def __init__(self) -> None:
        self.executed: list[tuple[str, dict[str, object]]] = []
        self.rows: dict[tuple[str, str], str | None] = {}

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
        if "SELECT cursor_value FROM connector_sync_cursors" in sql:
            key = (str(p["tenant_id"]), str(p["source_system"]))
            return _FakeResult((self.rows[key],)) if key in self.rows else _FakeResult(None)
        if "INSERT INTO connector_sync_cursors" in sql:
            key = (str(p["tenant_id"]), str(p["source_system"]))
            self.rows[key] = None if p.get("cursor_value") is None else str(p["cursor_value"])
        return _FakeResult(None)


def test_postgres_cursor_store_binds_tenant_and_persists() -> None:
    engine = _FakeEngine()
    store: CursorStore = PostgresCursorStore(engine=engine)

    assert store.get_cursor("tenant-a", "tally_prime") is None
    assert any(
        "set_config('app.current_tenant_id'" in sql and params.get("tenant_id") == "tenant-a"
        for sql, params in engine.executed
    )

    store.save_cursor(
        "tenant-a",
        "tally_prime",
        "2026-12-10T10:00:00+00:00",
        record_count=3,
    )
    assert any("INSERT INTO connector_sync_cursors" in sql for sql, _ in engine.executed)
    assert store.get_cursor("tenant-a", "tally_prime") == "2026-12-10T10:00:00+00:00"
    assert store.get_cursor("tenant-b", "tally_prime") is None


@pytest.mark.asyncio
async def test_sync_connector_uses_cursor_store_and_skips_already_synced_records() -> None:
    engine = _FakeEngine()
    store = PostgresCursorStore(engine=engine)

    first = await sync_connector(
        tenant_id="tenant-a",
        source_system="tally_prime",
        airgapped_mode=True,
        cursor_store=store,
    )
    assert first["accepted_count"] == 3
    saved_cursor = store.get_cursor("tenant-a", "tally_prime")
    assert saved_cursor is not None

    # Second run with stored cursor at latest record timestamp skips all 3 already-synced records
    second = await sync_connector(
        tenant_id="tenant-a",
        source_system="tally_prime",
        airgapped_mode=True,
        cursor_store=store,
    )
    assert second["accepted_count"] == 0
    assert second["mode"] == "replay"
    assert store.get_cursor("tenant-a", "tally_prime") == saved_cursor


def test_build_procrastinate_app_registers_periodic_connector_sync(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CONNECTOR_SYNC_CRON", "0 */4 * * *")
    connector = MagicMock()
    connector.schema = "procrastinate"
    app = build_procrastinate_app(connector)

    periodic_tasks = list(app.periodic_registry.periodic_tasks.values())
    periodic_names = [p.task.name for p in periodic_tasks]
    assert TASK_SYNC_CONNECTOR in periodic_names
    assert any(
        p.task.name == TASK_SYNC_CONNECTOR and p.cron == "0 */4 * * *"
        for p in periodic_tasks
    )
