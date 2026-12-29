---
type: community
cohesion: 0.40
members: 5
---

# Community 124

**Cohesion:** 0.40 - moderately connected
**Members:** 5 nodes

## Members
- [[.get_cursor()]] - code - apps/api/app/ingestion/connectors.py
- [[.save_cursor()]] - code - apps/api/app/ingestion/connectors.py
- [[CursorStore]] - code - apps/api/app/ingestion/connectors.py
- [[Protocol_1]] - code
- [[Protocol for tenant-scoped incremental connector sync cursors.]] - rationale - apps/api/app/ingestion/connectors.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_124
SORT file.name ASC
```

## Connections to other communities
- 2 edges to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 22]]
- 1 edge to [[_COMMUNITY_Community 52]]

## Top bridge nodes
- [[CursorStore]] - degree 8, connects to 3 communities