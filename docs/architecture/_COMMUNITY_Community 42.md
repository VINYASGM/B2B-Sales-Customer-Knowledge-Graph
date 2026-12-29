---
type: community
cohesion: 0.19
members: 23
---

# Community 42

**Cohesion:** 0.19 - loosely connected
**Members:** 23 nodes

## Members
- [[._bind_tenant()]] - code - apps/api/app/compliance/dpdp.py
- [[.execute_erasure()_1]] - code - apps/api/app/compliance/dpdp.py
- [[.find_personal_data_for_principal()]] - code - apps/api/app/compliance/dpdp.py
- [[.list_erasures()]] - code - apps/api/app/compliance/dpdp.py
- [[.list_for_tenant()]] - code - apps/api/app/compliance/dpdp.py
- [[.list_grievances()]] - code - apps/api/app/compliance/dpdp.py
- [[.list_notices()_1]] - code - apps/api/app/compliance/dpdp.py
- [[.list_overdue()]] - code - apps/api/app/compliance/dpdp.py
- [[.register_notice()_1]] - code - apps/api/app/compliance/dpdp.py
- [[.resolve()]] - code - apps/api/app/compliance/dpdp.py
- [[.resolve_grievance()]] - code - apps/api/app/compliance/dpdp.py
- [[.schedule_erasure()]] - code - apps/api/app/compliance/dpdp.py
- [[.schedule_erasure()_1]] - code - apps/api/app/compliance/dpdp.py
- [[.submit()]] - code - apps/api/app/compliance/dpdp.py
- [[.submit_grievance()]] - code - apps/api/app/compliance/dpdp.py
- [[Enforces DPDP 90-day maximum grievance redressal SLA.]] - rationale - apps/api/app/compliance/dpdp.py
- [[ErasureJob]] - code - apps/api/app/compliance/dpdp.py
- [[GrievanceTicket]] - code - apps/api/app/compliance/dpdp.py
- [[GrievanceWorkflow]] - code - apps/api/app/compliance/dpdp.py
- [[IdentifierType]] - code
- [[PostgreSQL 17 RLS-scoped store for DPDP notices, grievances, and erasure jobs.]] - rationale - apps/api/app/compliance/dpdp.py
- [[PostgresDPDPStore]] - code - apps/api/app/compliance/dpdp.py
- [[datetime]] - code

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_42
SORT file.name ASC
```

## Connections to other communities
- 30 edges to [[_COMMUNITY_Community 27]]
- 14 edges to [[_COMMUNITY_Community 41]]
- 12 edges to [[_COMMUNITY_Community 29]]
- 11 edges to [[_COMMUNITY_Community 44]]
- 4 edges to [[_COMMUNITY_Community 105]]
- 2 edges to [[_COMMUNITY_Community 19]]
- 2 edges to [[_COMMUNITY_Community 97]]
- 1 edge to [[_COMMUNITY_Community 43]]

## Top bridge nodes
- [[PostgresDPDPStore]] - degree 40, connects to 8 communities
- [[GrievanceWorkflow]] - degree 12, connects to 6 communities
- [[GrievanceTicket]] - degree 17, connects to 4 communities
- [[ErasureJob]] - degree 16, connects to 4 communities
- [[.execute_erasure()_1]] - degree 8, connects to 3 communities