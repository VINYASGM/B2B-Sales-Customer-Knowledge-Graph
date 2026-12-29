---
type: community
cohesion: 0.30
members: 5
---

# Community 123

**Cohesion:** 0.30 - loosely connected
**Members:** 5 nodes

## Members
- [[dot-__init__()_8]] - code - apps/api/app/core/audit.py
- [[AuditLogger]] - code - apps/api/app/core/audit.py
- [[Configure structlog to emit single-line JSON to stdout for SIEM forwarding.]] - rationale - apps/api/app/core/audit.py
- [[Writes structured logs to stdout and INSERT-only hash-chained rows to…]] - rationale - apps/api/app/core/audit.py
- [[configure_structlog()]] - code - apps/api/app/core/audit.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_123
SORT file.name ASC
```

## Connections to other communities
- 3 edges to [[_COMMUNITY_Community 60]]
- 2 edges to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 8]]

## Top bridge nodes
- [[AuditLogger]] - degree 6, connects to 3 communities
- [[configure_structlog()]] - degree 3, connects to 2 communities
- [[dot-__init__()_8]] - degree 2, connects to 1 community