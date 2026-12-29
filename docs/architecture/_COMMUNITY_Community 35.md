---
type: community
cohesion: 0.17
members: 27
---

# Community 35

**Cohesion:** 0.17 - loosely connected
**Members:** 27 nodes

## Members
- [[dot-_bind_tenant()_5]] - code - apps/api/app/compliance/suppression.py
- [[dot-add_tombstone()]] - code - apps/api/app/compliance/suppression.py
- [[dot-add_tombstone()_1]] - code - apps/api/app/compliance/suppression.py
- [[dot-evaluate_pre_send_bounce_gate()]] - code - apps/api/app/compliance/suppression.py
- [[dot-evaluate_pre_send_bounce_gate()_1]] - code - apps/api/app/compliance/suppression.py
- [[dot-is_suppressed()_2]] - code - apps/api/app/compliance/suppression.py
- [[dot-is_suppressed()_3]] - code - apps/api/app/compliance/suppression.py
- [[dot-is_tombstoned()_1]] - code - apps/api/app/compliance/suppression.py
- [[dot-is_tombstoned()_2]] - code - apps/api/app/compliance/suppression.py
- [[dot-list_suppressions()]] - code - apps/api/app/compliance/suppression.py
- [[dot-list_suppressions()_1]] - code - apps/api/app/compliance/suppression.py
- [[dot-suppress()]] - code - apps/api/app/compliance/suppression.py
- [[dot-suppress()_1]] - code - apps/api/app/compliance/suppression.py
- [[BounceGateResult]] - code - apps/api/app/compliance/suppression.py
- [[ErasureTombstone]] - code - apps/api/app/compliance/suppression.py
- [[Filter suppressedtombstoned recipients and enforce the 2% hard-bounce gate.]] - rationale - apps/api/app/compliance/suppression.py
- [[IdentifierType_3]] - code
- [[Persist cryptographic tombstone after PII purge to block future re-ingestion.]] - rationale - apps/api/app/compliance/suppression.py
- [[PostgreSQL 17 RLS-scoped suppression and tombstone registry (00010006 schema).]] - rationale - apps/api/app/compliance/suppression.py
- [[PostgresSuppressionStore]] - code - apps/api/app/compliance/suppression.py
- [[Return deterministic SHA-256 hash of normalized identifier for tombstones &…]] - rationale - apps/api/app/compliance/suppression.py
- [[Single globally synchronized opt-out & tombstone registry across all outreach…]] - rationale - apps/api/app/compliance/suppression.py
- [[SuppressionChannel_2]] - code
- [[SuppressionEntry_1]] - code - apps/api/app/compliance/suppression.py
- [[UnifiedSuppressionStore]] - code - apps/api/app/compliance/suppression.py
- [[hash_identifier()]] - code - apps/api/app/compliance/suppression.py
- [[test_unified_suppression_tombstone_and_bounce_gate()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_35
SORT file.name ASC
```

## Connections to other communities
- 14 edges to [[_COMMUNITY_Community 30]]
- 12 edges to [[_COMMUNITY_Community 25]]
- 8 edges to [[_COMMUNITY_Community 42]]
- 5 edges to [[_COMMUNITY_Community 8]]
- 4 edges to [[_COMMUNITY_Community 112]]
- 3 edges to [[_COMMUNITY_Community 20]]
- 3 edges to [[_COMMUNITY_Community 6]]
- 2 edges to [[_COMMUNITY_Community 69]]
- 2 edges to [[_COMMUNITY_Community 29]]
- 1 edge to [[_COMMUNITY_Community 32]]
- 1 edge to [[_COMMUNITY_Community 55]]

## Top bridge nodes
- [[hash_identifier()]] - degree 33, connects to 9 communities
- [[UnifiedSuppressionStore]] - degree 21, connects to 7 communities
- [[PostgresSuppressionStore]] - degree 16, connects to 6 communities
- [[BounceGateResult]] - degree 5, connects to 2 communities
- [[IdentifierType_3]] - degree 10, connects to 1 community