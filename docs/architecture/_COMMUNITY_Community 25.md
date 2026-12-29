---
type: community
cohesion: 0.13
members: 31
---

# Community 25

**Cohesion:** 0.13 - loosely connected
**Members:** 31 nodes

## Members
- [[dot-__init__()_24]] - code - apps/api/app/compliance/dpdp.py
- [[dot-__init__()_25]] - code - apps/api/tests/unit/test_phase_g_erasure_purge.py
- [[dot-_bind_tenant()_3]] - code - apps/api/app/compliance/dpdp.py
- [[dot-execute_erasure()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-find_personal_data_for_principal()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_erasures()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_for_tenant()_3]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_for_tenant()_4]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_grievances()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_notices()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_overdue()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-register_notice()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-resolve()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-resolve_grievance()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-schedule_erasure()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-submit()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-submit_grievance()]] - code - apps/api/app/compliance/dpdp.py
- [[Enforces DPDP 90-day maximum grievance redressal SLA.]] - rationale - apps/api/app/compliance/dpdp.py
- [[ErasureJob_1]] - code - apps/api/app/compliance/dpdp.py
- [[GrievanceTicket_1]] - code - apps/api/app/compliance/dpdp.py
- [[GrievanceWorkflow]] - code - apps/api/app/compliance/dpdp.py
- [[IdentifierType_1]] - code
- [[Locate matching personal data across account projections while counting…]] - rationale - apps/api/app/compliance/dpdp.py
- [[PostgreSQL 17 RLS-scoped store for DPDP notices, grievances, and erasure jobs.]] - rationale - apps/api/app/compliance/dpdp.py
- [[PostgresDPDPStore]] - code - apps/api/app/compliance/dpdp.py
- [[Scrub matching PII from account projection dict while retaining business…]] - rationale - apps/api/app/compliance/dpdp.py
- [[datetime_4]] - code
- [[find_personal_data_in_account_payloads()]] - code - apps/api/app/compliance/dpdp.py
- [[scrub_account_personal_data()]] - code - apps/api/app/compliance/dpdp.py
- [[test_postgres_dpdp_execute_erasure_purges_contacts_and_projections_atomically()]] - code - apps/api/tests/unit/test_phase_g_erasure_purge.py
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - code - apps/api/tests/unit/test_phase_g_erasure_purge.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_25
SORT file.name ASC
```

## Connections to other communities
- 23 edges to [[_COMMUNITY_Community 30]]
- 14 edges to [[_COMMUNITY_Community 29]]
- 12 edges to [[_COMMUNITY_Community 35]]
- 5 edges to [[_COMMUNITY_Community 8]]
- 4 edges to [[_COMMUNITY_Community 69]]
- 2 edges to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 1]]
- 1 edge to [[_COMMUNITY_Community 11]]
- 1 edge to [[_COMMUNITY_Community 6]]
- 1 edge to [[_COMMUNITY_Community 10]]

## Top bridge nodes
- [[find_personal_data_in_account_payloads()]] - degree 9, connects to 6 communities
- [[PostgresDPDPStore]] - degree 29, connects to 5 communities
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - degree 9, connects to 4 communities
- [[GrievanceTicket_1]] - degree 10, connects to 2 communities
- [[GrievanceWorkflow]] - degree 10, connects to 2 communities