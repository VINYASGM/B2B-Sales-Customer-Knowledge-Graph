---
type: community
cohesion: 0.33
members: 9
---

# Community 102

**Cohesion:** 0.33 - loosely connected
**Members:** 9 nodes

## Members
- [[MonkeyPatch_3]] - code
- [[RED tests for Phase 5 completion FR-H2 signed webhook, FR-H4 write-back execst]] - rationale - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[_sign()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_migration_0007_declares_rls_and_single_head()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_phase5_webhook_and_writeback_exec.py]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_stewardship_writeback_execute_endpoint()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_accepts_valid_hmac_and_parses_bom_fire()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_fails_closed_when_secret_unset()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_rejects_bad_signature_and_stale_timestamp()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_102
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 9]]
- 1 edge to [[_COMMUNITY_Community 7]]

## Top bridge nodes
- [[test_phase5_webhook_and_writeback_exec.py]] - degree 10, connects to 3 communities
- [[test_webhook_accepts_valid_hmac_and_parses_bom_fire()]] - degree 4, connects to 1 community
- [[test_webhook_rejects_bad_signature_and_stale_timestamp()]] - degree 4, connects to 1 community
- [[test_webhook_fails_closed_when_secret_unset()]] - degree 3, connects to 1 community
- [[test_stewardship_writeback_execute_endpoint()]] - degree 2, connects to 1 community