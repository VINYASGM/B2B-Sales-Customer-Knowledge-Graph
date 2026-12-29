---
type: community
cohesion: 0.10
members: 24
---

# Community 41

**Cohesion:** 0.10 - loosely connected
**Members:** 24 nodes

## Members
- [[.__init__()]] - code - apps/api/app/compliance/dpdp.py
- [[.admit_to_b2b_graph()]] - code - apps/api/app/compliance/dpdp.py
- [[.execute_erasure()]] - code - apps/api/app/compliance/dpdp.py
- [[.find_personal_data()_2]] - code - apps/api/app/graph/seed.py
- [[.list_for_tenant()_1]] - code - apps/api/app/compliance/dpdp.py
- [[.store_isolated_minor_record()]] - code - apps/api/app/compliance/dpdp.py
- [[Enforces 48-hour pre-erasure notice and writes hashed suppression tombstones on]] - rationale - apps/api/app/compliance/dpdp.py
- [[ErasureWorkflow]] - code - apps/api/app/compliance/dpdp.py
- [[India DPDP Act 2023  Rules 2025 & GDPR Art. 17 compliance workflows.]] - rationale - apps/api/app/compliance/dpdp.py
- [[LawfulBasis]] - code
- [[Locate matching personal data across account projections while counting retained]] - rationale - apps/api/app/compliance/dpdp.py
- [[MinorStudentPartitionGuard]] - code - apps/api/app/compliance/dpdp.py
- [[MinorStudentRecord]] - code - apps/api/app/compliance/dpdp.py
- [[Scrub matching PII from account projection dict while retaining business GSTINo]] - rationale - apps/api/app/compliance/dpdp.py
- [[Strictly partitions B2C minorstudent accounts out of B2B profiling graphs (ADR-]] - rationale - apps/api/app/compliance/dpdp.py
- [[Tag DPDP Section 3(c)(ii) exclusion for data made publicly available by the Data]] - rationale - apps/api/app/compliance/dpdp.py
- [[Unit tests for RLS context, Alembic isolation, OIDCSCIM auth, audit chain, and]] - rationale - apps/api/tests/unit/test_compliance_and_rls.py
- [[classify_dpdp_basis()]] - code - apps/api/app/compliance/dpdp.py
- [[dpdp.py]] - code - apps/api/app/compliance/dpdp.py
- [[find_personal_data_in_account_payloads()]] - code - apps/api/app/compliance/dpdp.py
- [[scrub_account_personal_data()]] - code - apps/api/app/compliance/dpdp.py
- [[test_compliance_and_rls.py]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[test_unified_suppression_tombstone_and_bounce_gate()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_41
SORT file.name ASC
```

## Connections to other communities
- 14 edges to [[_COMMUNITY_Community 42]]
- 11 edges to [[_COMMUNITY_Community 29]]
- 7 edges to [[_COMMUNITY_Community 44]]
- 4 edges to [[_COMMUNITY_Community 105]]
- 1 edge to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 97]]
- 1 edge to [[_COMMUNITY_Community 16]]
- 1 edge to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 30]]
- 1 edge to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 83]]
- 1 edge to [[_COMMUNITY_Community 47]]
- 1 edge to [[_COMMUNITY_Community 37]]
- 1 edge to [[_COMMUNITY_Community 56]]
- 1 edge to [[_COMMUNITY_Community 28]]

## Top bridge nodes
- [[ErasureWorkflow]] - degree 11, connects to 6 communities
- [[test_compliance_and_rls.py]] - degree 9, connects to 6 communities
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - degree 9, connects to 4 communities
- [[dpdp.py]] - degree 15, connects to 3 communities
- [[.execute_erasure()]] - degree 7, connects to 3 communities