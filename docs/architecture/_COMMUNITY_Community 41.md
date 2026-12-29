---
type: community
cohesion: 0.15
members: 25
---

# Community 41

**Cohesion:** 0.15 - loosely connected
**Members:** 25 nodes

## Members
- [[dot-_detect_batch_anomalies()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-_detect_record_wipe()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-evaluate_batch()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-get_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-non_null_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-reference_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-seed_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-update()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Any_17]] - code
- [[Details of a single field exhibiting sudden nullification.]] - rationale - apps/api/app/ingestion/models.py
- [[FieldAnomaly]] - code - apps/api/app/ingestion/models.py
- [[FieldBaseline]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Ghost Erasure bulk-null anomaly guard (EC-3). Detects sudden bulk nullification…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureGuard]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureResult]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Historical non-null fill statistics (rolling + high-water peak) for a…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Output of Ghost Erasure evaluation for an incoming episode batch.]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[QuarantineRecord]] - code - apps/api/app/ingestion/models.py
- [[Quarantined record or batch blocked by the Ghost Erasure guard (EC-3).]] - rationale - apps/api/app/ingestion/models.py
- [[Quarantines unexpected bulk null-overwrites while preserving valid baseline…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Return max of current rolling rate and high-water peak to defeat slow baseline…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Treat None, whitespace-only strings, empty containers, and null placeholders as…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[datetime_10]] - code
- [[ghost_erasure.py]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[is_effectively_null()]] - code - apps/api/app/ingestion/ghost_erasure.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_41
SORT file.name ASC
```

## Connections to other communities
- 10 edges to [[_COMMUNITY_Community 27]]
- 7 edges to [[_COMMUNITY_Community 24]]
- 7 edges to [[_COMMUNITY_Community 42]]
- 4 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 21]]
- 1 edge to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 32]]
- 1 edge to [[_COMMUNITY_Community 33]]

## Top bridge nodes
- [[ghost_erasure.py]] - degree 17, connects to 6 communities
- [[GhostErasureGuard]] - degree 16, connects to 5 communities
- [[dot-evaluate_batch()]] - degree 10, connects to 3 communities
- [[FieldBaseline]] - degree 10, connects to 2 communities
- [[FieldAnomaly]] - degree 7, connects to 2 communities