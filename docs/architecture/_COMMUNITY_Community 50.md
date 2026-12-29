---
type: community
cohesion: 0.13
members: 23
---

# Community 50

**Cohesion:** 0.13 - loosely connected
**Members:** 23 nodes

## Members
- [[dot-__init__()_34]] - code - apps/api/app/compliance/dpdp.py
- [[dot-admit_to_b2b_graph()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-execute_erasure()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-get_notice()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-is_tombstoned()_3]] - code - apps/api/app/compliance/suppression.py
- [[dot-list_for_tenant()_1]] - code - apps/api/app/compliance/dpdp.py
- [[dot-list_notices()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-register_notice()]] - code - apps/api/app/compliance/dpdp.py
- [[dot-store_isolated_minor_record()]] - code - apps/api/app/compliance/dpdp.py
- [[ComplianceViolationError]] - code - apps/api/app/compliance/dpdp.py
- [[DPDPNoticeMetadata]] - code - apps/api/app/compliance/dpdp.py
- [[DPDPNoticeRegistry]] - code - apps/api/app/compliance/dpdp.py
- [[Enforces 48-hour pre-erasure notice and writes hashed suppression tombstones on…]] - rationale - apps/api/app/compliance/dpdp.py
- [[ErasureWorkflow]] - code - apps/api/app/compliance/dpdp.py
- [[Exception]] - code
- [[LawfulBasis]] - code
- [[Manages versioned DPDP notices across English + all 22 scheduled Indian…]] - rationale - apps/api/app/compliance/dpdp.py
- [[MinorStudentPartitionGuard]] - code - apps/api/app/compliance/dpdp.py
- [[Raised when an operation violates DPDPGDPR invariants.]] - rationale - apps/api/app/compliance/dpdp.py
- [[Strictly partitions B2C minorstudent accounts out of B2B profiling graphs…]] - rationale - apps/api/app/compliance/dpdp.py
- [[Tag DPDP Section 3(c)(ii) exclusion for data made publicly available by the…]] - rationale - apps/api/app/compliance/dpdp.py
- [[classify_dpdp_basis()]] - code - apps/api/app/compliance/dpdp.py
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_50
SORT file.name ASC
```

## Connections to other communities
- 13 edges to [[_COMMUNITY_Community 29]]
- 11 edges to [[_COMMUNITY_Community 53]]
- 6 edges to [[_COMMUNITY_Community 51]]
- 6 edges to [[_COMMUNITY_Community 38]]
- 5 edges to [[_COMMUNITY_Community 47]]
- 4 edges to [[_COMMUNITY_Community 3]]
- 1 edge to [[_COMMUNITY_Community 17]]

## Top bridge nodes
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - degree 19, connects to 5 communities
- [[ComplianceViolationError]] - degree 16, connects to 5 communities
- [[ErasureWorkflow]] - degree 10, connects to 4 communities
- [[DPDPNoticeRegistry]] - degree 9, connects to 3 communities
- [[DPDPNoticeMetadata]] - degree 8, connects to 3 communities