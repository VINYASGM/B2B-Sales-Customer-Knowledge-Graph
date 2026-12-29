---
type: community
cohesion: 0.13
members: 32
---

# Community 21

**Cohesion:** 0.13 - loosely connected
**Members:** 32 nodes

## Members
- [[._has_pending_match()]] - code - apps/api/app/er/resolution.py
- [[._refresh_contested_flag()]] - code - apps/api/app/er/resolution.py
- [[._resolve_live_cluster_pair()]] - code - apps/api/app/er/resolution.py
- [[.adjudicate_match()]] - code - apps/api/app/er/resolution.py
- [[.contested_banner()]] - code - apps/api/app/er/resolution.py
- [[.enqueue_possible_match()]] - code - apps/api/app/er/resolution.py
- [[.flag_contested()]] - code - apps/api/app/er/resolution.py
- [[.list_pending_matches()]] - code - apps/api/app/er/resolution.py
- [[.merge_clusters()]] - code - apps/api/app/er/resolution.py
- [[.register_record()]] - code - apps/api/app/er/resolution.py
- [[.split_last_merge()]] - code - apps/api/app/er/resolution.py
- [[Any_7]] - code
- [[ClusterSnapshot]] - code - apps/api/app/er/resolution.py
- [[EntityCluster]] - code - apps/api/app/er/resolution.py
- [[FieldConflict]] - code - apps/api/app/er/resolution.py
- [[InvalidationEvent]] - code - apps/api/app/er/resolution.py
- [[Manages clusters, possible_match queue, contested banners, and reversible merge]] - rationale - apps/api/app/er/resolution.py
- [[MatchScore]] - code - apps/api/app/er/matcher.py
- [[MergeRecord]] - code - apps/api/app/er/resolution.py
- [[PermissionError]] - code
- [[PossibleMatchItem]] - code - apps/api/app/er/resolution.py
- [[Raised when an unauthorized role attempts a high-impact parent split.]] - rationale - apps/api/app/er/resolution.py
- [[ResolutionRegistry]] - code - apps/api/app/er/resolution.py
- [[Resolve current live cluster IDs through immutable xref lineage (survives prior]] - rationale - apps/api/app/er/resolution.py
- [[Resolved canonical cluster preserving immutable xref lineage and resolution vers]] - rationale - apps/api/app/er/resolution.py
- [[Reverse the most recent merge, bump resolution_version, and blacklist shared ema]] - rationale - apps/api/app/er/resolution.py
- [[Reversible entity resolution, survivorship precedence, possible_match queue, and]] - rationale - apps/api/app/er/resolution.py
- [[SegregationOfDutiesError]] - code - apps/api/app/er/resolution.py
- [[Select winning canonical values by source authority, epistemic rank, and recency]] - rationale - apps/api/app/er/resolution.py
- [[Version-bound invalidation event emitted on mergesplit (FR-M3, EC-5).]] - rationale - apps/api/app/er/resolution.py
- [[resolution.py]] - code - apps/api/app/er/resolution.py
- [[resolve_survivorship()]] - code - apps/api/app/er/resolution.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_21
SORT file.name ASC
```

## Connections to other communities
- 12 edges to [[_COMMUNITY_Community 63]]
- 10 edges to [[_COMMUNITY_Community 48]]
- 4 edges to [[_COMMUNITY_Community 87]]
- 2 edges to [[_COMMUNITY_Community 39]]
- 2 edges to [[_COMMUNITY_Community 65]]
- 2 edges to [[_COMMUNITY_Community 61]]
- 1 edge to [[_COMMUNITY_Community 38]]
- 1 edge to [[_COMMUNITY_Community 9]]

## Top bridge nodes
- [[ResolutionRegistry]] - degree 21, connects to 5 communities
- [[MatchScore]] - degree 15, connects to 4 communities
- [[resolve_survivorship()]] - degree 10, connects to 3 communities
- [[InvalidationEvent]] - degree 9, connects to 3 communities
- [[SegregationOfDutiesError]] - degree 8, connects to 3 communities