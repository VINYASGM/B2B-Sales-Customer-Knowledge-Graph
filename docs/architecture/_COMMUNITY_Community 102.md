---
type: community
cohesion: 0.36
members: 10
---

# Community 102

**Cohesion:** 0.36 - loosely connected
**Members:** 10 nodes

## Members
- [[dot-__init__()_3]] - code - apps/api/app/ingestion/connectors.py
- [[dot-_bind_tenant()]] - code - apps/api/app/ingestion/connectors.py
- [[dot-get_cursor()]] - code - apps/api/app/ingestion/connectors.py
- [[dot-list_cursors()]] - code - apps/api/app/ingestion/connectors.py
- [[dot-save_cursor()]] - code - apps/api/app/ingestion/connectors.py
- [[Any_1]] - code
- [[PostgreSQL 17 RLS-scoped cursor store backed by connector_sync_cursors…]] - rationale - apps/api/app/ingestion/connectors.py
- [[PostgresCursorStore]] - code - apps/api/app/ingestion/connectors.py
- [[asyncio_1]] - code
- [[test_sync_connector_uses_cursor_store_and_skips_already_synced_records()]] - code - apps/api/tests/unit/test_phase_g_cursor_store.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_102
SORT file.name ASC
```

## Connections to other communities
- 7 edges to [[_COMMUNITY_Community 54]]
- 5 edges to [[_COMMUNITY_Community 88]]
- 5 edges to [[_COMMUNITY_Community 40]]
- 4 edges to [[_COMMUNITY_Community 29]]
- 3 edges to [[_COMMUNITY_Community 74]]
- 2 edges to [[_COMMUNITY_Community 124]]
- 1 edge to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 14]]
- 1 edge to [[_COMMUNITY_Community 107]]

## Top bridge nodes
- [[dot-__init__()_3]] - degree 7, connects to 4 communities
- [[Any_1]] - degree 17, connects to 3 communities
- [[PostgresCursorStore]] - degree 14, connects to 3 communities
- [[test_sync_connector_uses_cursor_store_and_skips_already_synced_records()]] - degree 7, connects to 3 communities
- [[dot-list_cursors()]] - degree 4, connects to 1 community