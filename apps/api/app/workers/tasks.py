"""Procrastinate transactional task definitions for ingestion, ER, and unmerge cascades.

Per ADR-0010, Procrastinate runs in the isolated `procrastinate` PostgreSQL schema (zero Redis).
This module never creates a fake Procrastinate runtime: `build_procrastinate_app()` requires
the real `procrastinate` package. The underlying async task handlers remain directly testable.
"""
from __future__ import annotations

import gzip
import json
import os
import re
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.er.blocking import EntityRecord, SharedEmailBlacklist
from app.er.matcher import EntityMatcher
from app.er.resolution import InvalidationEvent, ResolutionRegistry
from app.ingestion.models import RawEpisode
from app.ingestion.pipeline import IngestionPipeline

PROCRASTINATE_SCHEMA = "procrastinate"

TASK_INGEST_EPISODE_BATCH = "ckg.ingest_episode_batch"
TASK_RUN_ENTITY_RESOLUTION = "ckg.run_entity_resolution"
TASK_CASCADE_UNMERGE_INVALIDATION = "ckg.cascade_unmerge_invalidation"
TASK_MAINTAIN_AUDIT_PARTITIONS = "ckg.maintain_audit_partitions"
TASK_SYNC_CONNECTOR = "ckg.sync_connector"

_AUDIT_PARTITION_RE = re.compile(r"^security_audit_logs_(\d{4})_(\d{2})$")

TASK_NAMES: dict[str, str] = {
    "ingest_episode_batch": TASK_INGEST_EPISODE_BATCH,
    "run_entity_resolution": TASK_RUN_ENTITY_RESOLUTION,
    "cascade_unmerge_invalidation": TASK_CASCADE_UNMERGE_INVALIDATION,
    "maintain_audit_partitions": TASK_MAINTAIN_AUDIT_PARTITIONS,
    "sync_connector": TASK_SYNC_CONNECTOR,
}

DEFAULT_QUEUES: dict[str, str] = {
    TASK_INGEST_EPISODE_BATCH: "ingestion",
    TASK_RUN_ENTITY_RESOLUTION: "entity_resolution",
    TASK_CASCADE_UNMERGE_INVALIDATION: "invalidation",
    TASK_MAINTAIN_AUDIT_PARTITIONS: "maintenance",
    TASK_SYNC_CONNECTOR: "ingestion",
}


async def ingest_episode_batch(
    *,
    tenant_id: str,
    source_system: str,
    batch_id: str,
    records: Sequence[dict[str, Any]],
    pipeline: IngestionPipeline | None = None,
    stale_after_hours: float = 24.0,
    allow_bulk_null_override: bool = False,
    override_reason: str | None = None,
) -> dict[str, Any]:
    """Ingest a batch of raw source records idempotently as SHA-256 RawEpisode payloads."""
    if not tenant_id or not source_system or not batch_id:
        raise ValueError("tenant_id, source_system, and batch_id must be non-empty.")

    active_pipeline = pipeline or IngestionPipeline()
    episodes: list[RawEpisode] = []
    for idx, rec in enumerate(records):
        source_id = str(
            rec.get("source_record_id")
            or rec.get("id")
            or rec.get("voucher_number")
            or rec.get("ticket_id")
            or f"{batch_id}:{idx}"
        )
        episodes.append(
            RawEpisode.create(
                tenant_id=tenant_id,
                source_system=source_system,
                source_record_id=source_id,
                raw_payload=dict(rec),
                connector_metadata={"batch_id": batch_id, "worker_task": TASK_INGEST_EPISODE_BATCH},
            )
        )

    result = active_pipeline.ingest_episodes(
        tenant_id=tenant_id,
        source_system=source_system,
        episodes=episodes,
        stale_after_hours=stale_after_hours,
        allow_bulk_null_override=allow_bulk_null_override,
        override_reason=override_reason,
    )
    return {
        "batch_id": batch_id,
        "tenant_id": tenant_id,
        "source_system": result.source_system,
        "accepted_count": len(result.accepted),
        "accepted_episode_ids": [ep.episode_id for ep in result.accepted],
        "duplicates_skipped": result.duplicates_skipped,
        "suppressed_blocked": result.suppressed_blocked,
        "quarantined_count": len(result.quarantined),
        "batch_quarantined": result.batch_quarantined,
    }


async def run_entity_resolution(
    *,
    tenant_id: str,
    run_id: str,
    records: Sequence[dict[str, Any]],
    registry: ResolutionRegistry | None = None,
    blacklist: SharedEmailBlacklist | None = None,
    max_block_size: int = 50,
    verify_gstin_checksum: bool = True,
) -> dict[str, Any]:
    """Execute smart blocking, hybrid scoring, auto-merge, and possible_match queueing."""
    if not tenant_id or not run_id:
        raise ValueError("tenant_id and run_id must be non-empty.")

    active_blacklist = blacklist or (registry.blacklist if registry else SharedEmailBlacklist())
    active_registry = registry or ResolutionRegistry(blacklist=active_blacklist)
    matcher = EntityMatcher(
        blacklist=active_blacklist,
        verify_gstin_checksum=verify_gstin_checksum,
    )

    entity_records: list[EntityRecord] = []
    for rec in records:
        if rec.get("tenant_id", tenant_id) != tenant_id:
            raise ValueError("Cross-tenant record passed into run_entity_resolution.")
        er_rec = EntityRecord(
            xref_id=str(rec["xref_id"]),
            tenant_id=tenant_id,
            source_system=str(rec["source_system"]),
            source_record_id=str(rec["source_record_id"]),
            episode_id=str(rec["episode_id"]),
            name=str(rec["name"]),
            pan=rec.get("pan"),
            gstin=rec.get("gstin"),
            cin=rec.get("cin"),
            email=rec.get("email"),
            domain=rec.get("domain"),
            phone=rec.get("phone"),
            city=rec.get("city"),
            state_code=rec.get("state_code"),
            payment_terms=rec.get("payment_terms"),
            epistemic_tier=str(rec.get("epistemic_tier", "OBSERVED_FACT")),
            recorded_at=str(rec.get("recorded_at", "")),
        )
        entity_records.append(er_rec)
        active_registry.register_record(er_rec)

    scores, blocking = matcher.match_records(entity_records, max_block_size=max_block_size)

    auto_merged: list[str] = []
    queued_possible: list[str] = []
    invalidation_events: list[InvalidationEvent] = []

    # Two-pass resolution: apply all AUTO_MERGE decisions before queuing POSSIBLE_MATCH items
    # so queued matches always reference live merged cluster IDs and deduplicate cleanly.
    for score in scores:
        if score.decision == "AUTO_MERGE":
            left_cid = active_registry.xref_to_cluster[score.left_xref_id]
            right_cid = active_registry.xref_to_cluster[score.right_xref_id]
            if left_cid == right_cid:
                continue
            merged, inv = active_registry.merge_clusters(
                left_cid,
                right_cid,
                actor_id=f"worker:{TASK_RUN_ENTITY_RESOLUTION}:{run_id}",
            )
            auto_merged.append(merged.cluster_id)
            invalidation_events.append(inv)

    seen_queued_ids: set[str] = set()
    for score in scores:
        if score.decision == "POSSIBLE_MATCH":
            left_cid = active_registry.xref_to_cluster[score.left_xref_id]
            right_cid = active_registry.xref_to_cluster[score.right_xref_id]
            if left_cid == right_cid:
                continue
            item = active_registry.enqueue_possible_match(score, mark_contested=True)
            if item.match_id not in seen_queued_ids:
                seen_queued_ids.add(item.match_id)
                queued_possible.append(item.match_id)

    return {
        "run_id": run_id,
        "tenant_id": tenant_id,
        "record_count": len(entity_records),
        "naive_comparisons": blocking.naive_comparisons,
        "candidate_count": blocking.candidate_count,
        "comparisons_avoided": blocking.comparisons_avoided,
        "isolated_supernodes": len(blocking.isolated_supernodes),
        "auto_merged_count": len(auto_merged),
        "possible_match_count": len(queued_possible),
        "invalidation_event_ids": [ev.event_id for ev in invalidation_events],
    }


async def cascade_unmerge_invalidation(
    *,
    tenant_id: str,
    cluster_ids: Sequence[str],
    old_resolution_version: int,
    new_resolution_version: int,
    reason: str,
    artifact_types: Sequence[str] = ("account_brief", "rollup", "signal"),
    invalidator: Callable[[dict[str, Any]], Awaitable[int]] | None = None,
) -> dict[str, Any]:
    """Invalidate version-bound downstream artifacts after a merge or unmerge/split (FR-M3, EC-5)."""
    if not tenant_id:
        raise ValueError("tenant_id must be non-empty.")
    if not cluster_ids:
        raise ValueError("cluster_ids must contain at least one cluster identifier.")
    if new_resolution_version <= old_resolution_version:
        raise ValueError("new_resolution_version must be strictly greater than old_resolution_version.")

    payload: dict[str, Any] = {
        "tenant_id": tenant_id,
        "cluster_ids": list(dict.fromkeys(cluster_ids)),
        "old_resolution_version": old_resolution_version,
        "new_resolution_version": new_resolution_version,
        "reason": reason,
        "artifact_types": list(artifact_types),
    }

    invalidated_count = 0
    if invalidator is not None:
        invalidated_count = int(await invalidator(payload))

    return {
        **payload,
        "invalidated_artifact_count": invalidated_count,
        "status": "completed",
    }


async def maintain_audit_partitions(
    *,
    reference_date: datetime | None = None,
    retention_days: int = 365,
    ensure_partition: Callable[[str], Awaitable[str]] | None = None,
    list_partitions: Callable[[], Awaitable[list[str]]] | None = None,
    archive_partition: Callable[[str], Awaitable[None]] | None = None,
    drop_partition: Callable[[str], Awaitable[None]] | None = None,
) -> dict[str, Any]:
    """Ensure current + next month security_audit_logs partitions and archive/drop expired ones."""
    now = reference_date or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    current_month = datetime(now.year, now.month, 1, tzinfo=UTC)
    if now.month == 12:
        next_month = datetime(now.year + 1, 1, 1, tzinfo=UTC)
    else:
        next_month = datetime(now.year, now.month + 1, 1, tzinfo=UTC)

    target_months = [current_month.date().isoformat(), next_month.date().isoformat()]
    created_partitions: list[str] = []
    if ensure_partition is not None:
        for month_iso in target_months:
            created_partitions.append(await ensure_partition(month_iso))

    cutoff = now - timedelta(days=retention_days)
    archived_partitions: list[str] = []
    dropped_partitions: list[str] = []

    if list_partitions is not None:
        for name in await list_partitions():
            match = _AUDIT_PARTITION_RE.match(name)
            if not match:
                continue
            year = int(match.group(1))
            month = int(match.group(2))
            if not (1 <= month <= 12):
                continue
            # Partition end boundary is the first instant of the following month.
            end_year, end_month = (year + 1, 1) if month == 12 else (year, month + 1)
            part_end = datetime(end_year, end_month, 1, tzinfo=UTC)
            if part_end < cutoff:
                if archive_partition is not None:
                    await archive_partition(name)
                    archived_partitions.append(name)
                if drop_partition is not None:
                    await drop_partition(name)
                    dropped_partitions.append(name)

    return {
        "target_months": target_months,
        "created_partitions": created_partitions,
        "archived_partitions": archived_partitions,
        "dropped_partitions": dropped_partitions,
        "retention_days": retention_days,
    }


def _parse_cursor_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _extract_record_timestamp(record: dict[str, Any]) -> datetime | None:
    raw = record.get("updated_at") or record.get("modified_at") or record.get("created_at")
    if not isinstance(raw, str):
        return None
    return _parse_cursor_timestamp(raw)


async def sync_connector(
    *,
    tenant_id: str,
    source_system: str,
    airgapped_mode: bool = True,
    allow_live_http: bool = False,
    cursor_store: Any | None = None,
    pipeline: IngestionPipeline | None = None,
) -> dict[str, Any]:
    """Run incremental connector sync with replay fallback in air-gapped mode and staleness output."""
    from app.ingestion.connectors import build_default_replay_connectors

    connectors = build_default_replay_connectors()
    connector = connectors.get(source_system)
    if connector is None:
        raise ValueError(f"Unknown connector source_system: {source_system!r}")

    mode = "replay" if (airgapped_mode or not allow_live_http) else "live"
    connector.mode = mode  # type: ignore[assignment]
    connector.airgapped_mode = airgapped_mode
    connector.allow_live_http = allow_live_http

    prev_cursor: str | None = None
    if cursor_store is not None:
        get_fn = getattr(cursor_store, "get_cursor", None)
        if callable(get_fn):
            raw_cur = get_fn(tenant_id, source_system)
            prev_cursor = None if raw_cur is None else str(raw_cur)
        elif isinstance(cursor_store, dict):
            prev_cursor = cursor_store.get((tenant_id, source_system))

    since_dt = _parse_cursor_timestamp(prev_cursor)
    records = connector.fetch_raw_records(since=since_dt)
    if since_dt is not None:
        filtered: list[dict[str, Any]] = []
        for rec in records:
            rec_ts = _extract_record_timestamp(rec)
            if rec_ts is None or rec_ts > since_dt:
                filtered.append(rec)
        records = filtered

    batch = await ingest_episode_batch(
        tenant_id=tenant_id,
        source_system=source_system,
        batch_id=f"sync-{source_system}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        records=records,
        pipeline=pipeline,
        stale_after_hours=connector.stale_after_hours,
    )

    connector_cursor = getattr(connector, "last_cursor", None)
    if connector_cursor is not None:
        cursor_value: str | None = str(connector_cursor)
    else:
        record_timestamps = [
            ts for rec in records if (ts := _extract_record_timestamp(rec)) is not None
        ]
        cursor_value = max(record_timestamps).isoformat() if record_timestamps else prev_cursor

    if cursor_store is not None:
        save_fn = getattr(cursor_store, "save_cursor", None)
        if callable(save_fn):
            save_fn(
                tenant_id,
                source_system,
                cursor_value,
                record_count=len(records),
            )
        elif isinstance(cursor_store, dict):
            cursor_store[(tenant_id, source_system)] = cursor_value

    health = connector.record_sync_result(
        record_count=len(records),
        quarantined_count=batch["quarantined_count"],
    )
    return {
        **batch,
        "mode": mode,
        "cursor": cursor_value,
        "is_stale": health.is_stale(),
    }


TASK_HANDLERS: dict[str, Callable[..., Awaitable[dict[str, Any]]]] = {
    TASK_INGEST_EPISODE_BATCH: ingest_episode_batch,
    TASK_RUN_ENTITY_RESOLUTION: run_entity_resolution,
    TASK_CASCADE_UNMERGE_INVALIDATION: cascade_unmerge_invalidation,
    TASK_MAINTAIN_AUDIT_PARTITIONS: maintain_audit_partitions,
    TASK_SYNC_CONNECTOR: sync_connector,
}


def _validate_audit_partition_name(partition_name: str) -> str:
    match = _AUDIT_PARTITION_RE.match(partition_name)
    if not match or not (1 <= int(match.group(2)) <= 12):
        raise ValueError(f"Invalid audit partition name: {partition_name!r}")
    return partition_name


def build_postgres_audit_partition_callbacks(
    *,
    engine: Any,
    archive_dir: str | Path,
) -> tuple[
    Callable[[str], Awaitable[str]],
    Callable[[], Awaitable[list[str]]],
    Callable[[str], Awaitable[None]],
    Callable[[str], Awaitable[None]],
]:
    """Build Postgres callbacks for monthly audit partition creation, archive (.ndjson.gz), and drop."""
    target_dir = Path(archive_dir)
    if not str(target_dir).strip():
        raise ValueError("AUDIT_ARCHIVE_DIR must be non-empty.")

    async def _ensure_partition(month_iso: str) -> str:
        from sqlalchemy import text

        with engine.begin() as conn:
            result = conn.execute(
                text("SELECT ensure_security_audit_partition(CAST(:month_start AS date))"),
                {"month_start": month_iso},
            )
            return str(result.scalar_one())

    async def _list_partitions() -> list[str]:
        from sqlalchemy import text

        with engine.begin() as conn:
            result = conn.execute(
                text(
                    """
                    SELECT child.relname AS child_name
                    FROM pg_inherits
                    JOIN pg_class parent ON pg_inherits.inhparent = parent.oid
                    JOIN pg_class child ON pg_inherits.inhrelid = child.oid
                    WHERE parent.relname = 'security_audit_logs'
                    ORDER BY child.relname
                    """
                )
            )
            return [str(name) for name in result.scalars().all()]

    async def _archive_partition(partition_name: str) -> None:
        from sqlalchemy import text

        safe_name = _validate_audit_partition_name(partition_name)
        target_dir.mkdir(parents=True, exist_ok=True)
        final_path = target_dir / f"{safe_name}.ndjson.gz"
        tmp_path = target_dir / f".{safe_name}.ndjson.gz.tmp"
        with engine.begin() as conn:
            rows = conn.execute(text(f"SELECT * FROM {safe_name}")).mappings().all()
        with gzip.open(tmp_path, "wt", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(dict(row), default=str, sort_keys=True) + "\n")
        tmp_path.replace(final_path)

    async def _drop_partition(partition_name: str) -> None:
        from sqlalchemy import text

        safe_name = _validate_audit_partition_name(partition_name)
        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {safe_name}"))

    return _ensure_partition, _list_partitions, _archive_partition, _drop_partition


def build_procrastinate_app(
    connector: Any,
    *,
    schema: str = PROCRASTINATE_SCHEMA,
    audit_engine: Any | None = None,
    audit_archive_dir: str | Path | None = None,
    cursor_store: Any | None = None,
) -> Any:
    """Create a real Procrastinate App with P2 tasks registered on the `procrastinate` schema.

    Procrastinate v2 selects its schema via Postgres `search_path` on the connector pool;
    this helper enforces that callers do not override the isolated `procrastinate` schema.
    Requires the genuine `procrastinate` package. Never returns a fake/mock app.
    """
    if schema != PROCRASTINATE_SCHEMA:
        raise ValueError(
            f"Procrastinate schema must remain isolated as '{PROCRASTINATE_SCHEMA}', got '{schema}'."
        )
    connector_schema = getattr(connector, "schema", None)
    if connector_schema is not None and connector_schema != PROCRASTINATE_SCHEMA:
        raise ValueError(
            f"Connector schema '{connector_schema}' violates ADR-0010 isolation "
            f"(expected '{PROCRASTINATE_SCHEMA}')."
        )

    import procrastinate  # type: ignore[import-not-found]

    app = procrastinate.App(connector=connector)

    @app.task(name=TASK_INGEST_EPISODE_BATCH, queue=DEFAULT_QUEUES[TASK_INGEST_EPISODE_BATCH])
    async def _ingest_task(
        tenant_id: str,
        source_system: str,
        batch_id: str,
        records: list[dict[str, Any]],
        stale_after_hours: float = 24.0,
        allow_bulk_null_override: bool = False,
        override_reason: str | None = None,
    ) -> dict[str, Any]:
        return await ingest_episode_batch(
            tenant_id=tenant_id,
            source_system=source_system,
            batch_id=batch_id,
            records=records,
            stale_after_hours=stale_after_hours,
            allow_bulk_null_override=allow_bulk_null_override,
            override_reason=override_reason,
        )

    @app.task(name=TASK_RUN_ENTITY_RESOLUTION, queue=DEFAULT_QUEUES[TASK_RUN_ENTITY_RESOLUTION])
    async def _er_task(
        tenant_id: str,
        run_id: str,
        records: list[dict[str, Any]],
        max_block_size: int = 50,
        verify_gstin_checksum: bool = True,
    ) -> dict[str, Any]:
        return await run_entity_resolution(
            tenant_id=tenant_id,
            run_id=run_id,
            records=records,
            max_block_size=max_block_size,
            verify_gstin_checksum=verify_gstin_checksum,
        )

    @app.task(
        name=TASK_CASCADE_UNMERGE_INVALIDATION,
        queue=DEFAULT_QUEUES[TASK_CASCADE_UNMERGE_INVALIDATION],
    )
    async def _cascade_task(
        tenant_id: str,
        cluster_ids: list[str],
        old_resolution_version: int,
        new_resolution_version: int,
        reason: str,
        artifact_types: list[str] | None = None,
    ) -> dict[str, Any]:
        return await cascade_unmerge_invalidation(
            tenant_id=tenant_id,
            cluster_ids=cluster_ids,
            old_resolution_version=old_resolution_version,
            new_resolution_version=new_resolution_version,
            reason=reason,
            artifact_types=artifact_types or ("account_brief", "rollup", "signal"),
        )

    @app.periodic(cron="0 2 1 * *")
    @app.task(
        name=TASK_MAINTAIN_AUDIT_PARTITIONS,
        queue=DEFAULT_QUEUES[TASK_MAINTAIN_AUDIT_PARTITIONS],
    )
    async def _maintain_partitions_task(
        timestamp: int,
        retention_days: int = 365,
    ) -> dict[str, Any]:
        del timestamp
        if audit_engine is not None and audit_archive_dir:
            ensure_cb, list_cb, archive_cb, drop_cb = build_postgres_audit_partition_callbacks(
                engine=audit_engine,
                archive_dir=audit_archive_dir,
            )
            return await maintain_audit_partitions(
                retention_days=retention_days,
                ensure_partition=ensure_cb,
                list_partitions=list_cb,
                archive_partition=archive_cb,
                drop_partition=drop_cb,
            )
        return await maintain_audit_partitions(retention_days=retention_days)

    sync_cron = os.getenv("CONNECTOR_SYNC_CRON", "0 */6 * * *")

    @app.periodic(cron=sync_cron)
    @app.task(
        name=TASK_SYNC_CONNECTOR,
        queue=DEFAULT_QUEUES[TASK_SYNC_CONNECTOR],
    )
    async def _sync_connector_task(
        timestamp: int = 0,
        tenant_id: str | None = None,
        source_system: str | None = None,
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
    ) -> dict[str, Any]:
        del timestamp
        effective_tenant = tenant_id or os.getenv("CONNECTOR_SYNC_TENANT_ID", "tenant-default")
        effective_airgapped = (
            airgapped_mode
            if airgapped_mode is not None
            else os.getenv("AIRGAPPED_MODE", "true").strip().lower() not in {"0", "false", "no", "off"}
        )
        sources = (
            [source_system]
            if source_system
            else [
                s.strip()
                for s in os.getenv("CONNECTOR_SYNC_SOURCES", "tally_prime,hubspot,zoho_crm").split(",")
                if s.strip()
            ]
        )
        results: dict[str, Any] = {}
        for src in sources:
            results[src] = await sync_connector(
                tenant_id=effective_tenant,
                source_system=src,
                airgapped_mode=effective_airgapped,
                allow_live_http=allow_live_http,
                cursor_store=cursor_store,
            )
        return results[sources[0]] if len(sources) == 1 else {"results": results}

    return app
