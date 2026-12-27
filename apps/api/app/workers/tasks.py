"""Procrastinate transactional task definitions for ingestion, ER, and unmerge cascades.

Per ADR-0010, Procrastinate runs in the isolated `procrastinate` PostgreSQL schema (zero Redis).
This module never creates a fake Procrastinate runtime: `build_procrastinate_app()` requires
the real `procrastinate` package. The underlying async task handlers remain directly testable.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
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

TASK_NAMES: dict[str, str] = {
    "ingest_episode_batch": TASK_INGEST_EPISODE_BATCH,
    "run_entity_resolution": TASK_RUN_ENTITY_RESOLUTION,
    "cascade_unmerge_invalidation": TASK_CASCADE_UNMERGE_INVALIDATION,
}

DEFAULT_QUEUES: dict[str, str] = {
    TASK_INGEST_EPISODE_BATCH: "ingestion",
    TASK_RUN_ENTITY_RESOLUTION: "entity_resolution",
    TASK_CASCADE_UNMERGE_INVALIDATION: "invalidation",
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


TASK_HANDLERS: dict[str, Callable[..., Awaitable[dict[str, Any]]]] = {
    TASK_INGEST_EPISODE_BATCH: ingest_episode_batch,
    TASK_RUN_ENTITY_RESOLUTION: run_entity_resolution,
    TASK_CASCADE_UNMERGE_INVALIDATION: cascade_unmerge_invalidation,
}


def build_procrastinate_app(connector: Any, *, schema: str = PROCRASTINATE_SCHEMA) -> Any:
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

    return app
