---
type: community
cohesion: 0.15
members: 26
---

# Community 34

**Cohesion:** 0.15 - loosely connected
**Members:** 26 nodes

## Members
- [[.__init__()_25]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[._detect_batch_anomalies()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[._detect_record_wipe()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.evaluate_batch()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.get_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.non_null_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.reference_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.seed_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[.update()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Any_12]] - code
- [[Details of a single field exhibiting sudden nullification.]] - rationale - apps/api/app/ingestion/models.py
- [[FieldAnomaly]] - code - apps/api/app/ingestion/models.py
- [[FieldBaseline]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Ghost Erasure bulk-null anomaly guard (EC-3).  Detects sudden bulk nullificati]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureGuard]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureResult]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Historical non-null fill statistics (rolling + high-water peak) for a tenantsou]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Output of Ghost Erasure evaluation for an incoming episode batch.]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[QuarantineRecord]] - code - apps/api/app/ingestion/models.py
- [[Quarantined record or batch blocked by the Ghost Erasure guard (EC-3).]] - rationale - apps/api/app/ingestion/models.py
- [[Quarantines unexpected bulk null-overwrites while preserving valid baseline upda]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Return max of current rolling rate and high-water peak to defeat slow baseline p]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Treat None, whitespace-only strings, empty containers, and null placeholders as]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[datetime_4]] - code
- [[ghost_erasure.py]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[is_effectively_null()]] - code - apps/api/app/ingestion/ghost_erasure.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_34
SORT file.name ASC
```

## Connections to other communities
- 12 edges to [[_COMMUNITY_Community 17]]
- 3 edges to [[_COMMUNITY_Community 71]]
- 2 edges to [[_COMMUNITY_Community 24]]

## Top bridge nodes
- [[GhostErasureGuard]] - degree 17, connects to 2 communities
- [[.evaluate_batch()]] - degree 11, connects to 2 communities
- [[FieldBaseline]] - degree 11, connects to 1 community
- [[._detect_batch_anomalies()]] - degree 7, connects to 1 community
- [[FieldAnomaly]] - degree 7, connects to 1 community