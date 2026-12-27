"""Transactional Procrastinate job enqueue helpers over an active SQLAlchemy AsyncSession.

Per ADR-0010, jobs are ALWAYS deferred inside the caller's open SQLAlchemy transaction using
Procrastinate 3.x's `procrastinate.procrastinate_defer_jobs_v2` SQL function (reusing P1's
`app.core.db.defer_procrastinate_job` when available). Never creates a pool-owning
`PsycopgConnector`, and never calls `session.commit()` or `session.close()`.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from app.er.resolution import InvalidationEvent
from app.workers.tasks import (
    DEFAULT_QUEUES,
    TASK_CASCADE_UNMERGE_INVALIDATION,
    TASK_INGEST_EPISODE_BATCH,
    TASK_RUN_ENTITY_RESOLUTION,
)

DEFER_JOB_SQL = """
    SELECT unnest(
        procrastinate.procrastinate_defer_jobs_v2(
            ARRAY[
                ROW(
                    CAST(:queue_name AS character varying),
                    CAST(:task_name AS character varying),
                    CAST(:priority AS integer),
                    CAST(:lock AS text),
                    CAST(:queueing_lock AS text),
                    CAST(:args AS jsonb),
                    CAST(NULL AS timestamp with time zone),
                    CAST('ordered' AS procrastinate.procrastinate_lock_mode)
                )::procrastinate.procrastinate_job_to_defer_v2
            ]
        )
    )
"""


async def defer_job_in_session(
    session: Any,
    task_name: str,
    args: dict[str, Any],
    *,
    queue: str = "default",
    priority: int = 0,
    lock: str | None = None,
    queueing_lock: str | None = None,
) -> int:
    """Defer a Procrastinate job strictly inside the active SQLAlchemy AsyncSession.

    1. Delegates to P1's `app.core.db.defer_procrastinate_job` when P1 is present.
    2. Otherwise executes the exact `procrastinate.procrastinate_defer_jobs_v2` SQL via
       `sqlalchemy.text` directly on `session` without committing or closing it.
    """
    if session is None:
        raise ValueError("An active SQLAlchemy AsyncSession is required for transactional deferral.")
    if task_name not in DEFAULT_QUEUES:
        raise ValueError(f"Unknown P2 Procrastinate task name: '{task_name}'.")

    # Validate canonical JSON serialization before touching the database session.
    serialized_args = json.dumps(args, separators=(",", ":"), sort_keys=True)

    try:
        from app.core.db import defer_procrastinate_job as p1_defer  # type: ignore[import-not-found]
    except ImportError:
        p1_defer = None

    if p1_defer is not None:
        return int(
            await p1_defer(
                session,
                task_name,
                args,
                queue=queue,
                priority=priority,
                lock=lock,
                queueing_lock=queueing_lock,
            )
        )

    from sqlalchemy import text  # type: ignore[import-not-found]

    await session.execute(
        text("SELECT set_config('search_path', 'procrastinate, public', true)")
    )
    result = await session.execute(
        text(DEFER_JOB_SQL),
        {
            "queue_name": queue,
            "task_name": task_name,
            "priority": priority,
            "lock": lock,
            "queueing_lock": queueing_lock,
            "args": serialized_args,
        },
    )
    return int(result.scalar_one())


async def enqueue_ingest_episode_batch(
    session: Any,
    *,
    tenant_id: str,
    source_system: str,
    batch_id: str,
    records: Sequence[dict[str, Any]],
    stale_after_hours: float = 24.0,
    allow_bulk_null_override: bool = False,
    override_reason: str | None = None,
    priority: int = 0,
) -> int:
    """Enqueue `ckg.ingest_episode_batch` atomically on the active AsyncSession."""
    lock_key = f"ingest:{tenant_id}:{source_system.lower()}:{batch_id}"
    return await defer_job_in_session(
        session,
        TASK_INGEST_EPISODE_BATCH,
        {
            "tenant_id": tenant_id,
            "source_system": source_system.lower(),
            "batch_id": batch_id,
            "records": [dict(r) for r in records],
            "stale_after_hours": stale_after_hours,
            "allow_bulk_null_override": allow_bulk_null_override,
            "override_reason": override_reason,
        },
        queue=DEFAULT_QUEUES[TASK_INGEST_EPISODE_BATCH],
        priority=priority,
        queueing_lock=lock_key,
    )


async def enqueue_entity_resolution(
    session: Any,
    *,
    tenant_id: str,
    run_id: str,
    records: Sequence[dict[str, Any]],
    max_block_size: int = 50,
    verify_gstin_checksum: bool = True,
    priority: int = 0,
) -> int:
    """Enqueue `ckg.run_entity_resolution` atomically on the active AsyncSession."""
    lock_key = f"er:{tenant_id}:{run_id}"
    return await defer_job_in_session(
        session,
        TASK_RUN_ENTITY_RESOLUTION,
        {
            "tenant_id": tenant_id,
            "run_id": run_id,
            "records": [dict(r) for r in records],
            "max_block_size": max_block_size,
            "verify_gstin_checksum": verify_gstin_checksum,
        },
        queue=DEFAULT_QUEUES[TASK_RUN_ENTITY_RESOLUTION],
        priority=priority,
        lock=f"er-tenant:{tenant_id}",
        queueing_lock=lock_key,
    )


async def enqueue_cascade_unmerge_invalidation(
    session: Any,
    *,
    event: InvalidationEvent,
    priority: int = 10,
) -> int:
    """Enqueue `ckg.cascade_unmerge_invalidation` atomically on the active AsyncSession."""
    sorted_ids = ",".join(sorted(event.affected_cluster_ids))
    lock_key = f"invalidate:{event.tenant_id}:{sorted_ids}:v{event.new_resolution_version}"
    return await defer_job_in_session(
        session,
        TASK_CASCADE_UNMERGE_INVALIDATION,
        {
            "tenant_id": event.tenant_id,
            "cluster_ids": list(event.affected_cluster_ids),
            "old_resolution_version": event.old_resolution_version,
            "new_resolution_version": event.new_resolution_version,
            "reason": event.reason,
            "artifact_types": list(event.artifact_types),
        },
        queue=DEFAULT_QUEUES[TASK_CASCADE_UNMERGE_INVALIDATION],
        priority=priority,
        queueing_lock=lock_key,
    )
