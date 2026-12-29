---
type: community
cohesion: 0.19
members: 23
---

# Community 44

**Cohesion:** 0.19 - loosely connected
**Members:** 23 nodes

## Members
- [[._bind_tenant()_1]] - code - apps/api/app/compliance/suppression.py
- [[.add_tombstone()_1]] - code - apps/api/app/compliance/suppression.py
- [[.add_tombstone()]] - code - apps/api/app/compliance/suppression.py
- [[.evaluate_pre_send_bounce_gate()_1]] - code - apps/api/app/compliance/suppression.py
- [[.is_suppressed()_1]] - code - apps/api/app/compliance/suppression.py
- [[.is_suppressed()]] - code - apps/api/app/compliance/suppression.py
- [[.is_tombstoned()_1]] - code - apps/api/app/compliance/suppression.py
- [[.is_tombstoned()]] - code - apps/api/app/compliance/suppression.py
- [[.list_suppressions()_1]] - code - apps/api/app/compliance/suppression.py
- [[.suppress()_1]] - code - apps/api/app/compliance/suppression.py
- [[.suppress()]] - code - apps/api/app/compliance/suppression.py
- [[ErasureTombstone]] - code - apps/api/app/compliance/suppression.py
- [[IdentifierType_1]] - code
- [[Persist cryptographic tombstone after PII purge to block future re-ingestion.]] - rationale - apps/api/app/compliance/suppression.py
- [[PostgreSQL 17 RLS-scoped suppression and tombstone registry (00010006 schema).]] - rationale - apps/api/app/compliance/suppression.py
- [[PostgresSuppressionStore]] - code - apps/api/app/compliance/suppression.py
- [[Return deterministic SHA-256 hash of normalized identifier for tombstones & supp]] - rationale - apps/api/app/compliance/suppression.py
- [[SuppressionEntry]] - code - apps/api/app/compliance/suppression.py
- [[Unified global suppression list, hashed erasure tombstones, and 2% pre-send har]] - rationale - apps/api/app/compliance/suppression.py
- [[hash_identifier()]] - code - apps/api/app/compliance/suppression.py
- [[normalize_identifier()]] - code - apps/api/app/compliance/suppression.py
- [[suppression.py]] - code - apps/api/app/compliance/suppression.py
- [[test_postgres_suppression_store_binds_rls_and_persists_entries()]] - code - apps/api/tests/unit/test_suppression_persistence.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_44
SORT file.name ASC
```

## Connections to other communities
- 11 edges to [[_COMMUNITY_Community 42]]
- 10 edges to [[_COMMUNITY_Community 29]]
- 7 edges to [[_COMMUNITY_Community 41]]
- 3 edges to [[_COMMUNITY_Community 105]]
- 2 edges to [[_COMMUNITY_Community 8]]
- 1 edge to [[_COMMUNITY_Community 109]]
- 1 edge to [[_COMMUNITY_Community 27]]
- 1 edge to [[_COMMUNITY_Community 23]]
- 1 edge to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 97]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 145]]

## Top bridge nodes
- [[PostgresSuppressionStore]] - degree 25, connects to 7 communities
- [[hash_identifier()]] - degree 27, connects to 5 communities
- [[suppression.py]] - degree 8, connects to 2 communities
- [[test_postgres_suppression_store_binds_rls_and_persists_entries()]] - degree 4, connects to 2 communities
- [[.is_suppressed()_1]] - degree 6, connects to 1 community