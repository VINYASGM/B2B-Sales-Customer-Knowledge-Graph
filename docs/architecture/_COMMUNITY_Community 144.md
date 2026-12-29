---
type: community
cohesion: 0.67
members: 3
---

# Community 144

**Cohesion:** 0.67 - moderately connected
**Members:** 3 nodes

## Members
- [[Phase B4 RED tests automated monthly audit log partition creation & 365-day ret]] - rationale - apps/api/tests/unit/test_audit_partition_worker.py
- [[test_audit_partition_worker.py]] - code - apps/api/tests/unit/test_audit_partition_worker.py
- [[test_maintain_audit_partitions_creates_next_and_archives_expired()]] - code - apps/api/tests/unit/test_audit_partition_worker.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_144
SORT file.name ASC
```
