---
source_file: "apps/api/app/workers/tasks.py"
type: "code"
community: "Community 14"
location: "L414"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_14
---

# build_postgres_audit_partition_callbacks()

## Connections
- [[Any_4]] - `references` [EXTRACTED]
- [[Build Postgres callbacks for monthly audit partition creation, archive…]] - `rationale_for` [EXTRACTED]
- [[Path_3]] - `references` [EXTRACTED]
- [[_archive_partition()]] - `indirect_call` [INFERRED]
- [[_drop_partition()]] - `indirect_call` [INFERRED]
- [[_ensure_partition()]] - `indirect_call` [INFERRED]
- [[_list_partitions()]] - `indirect_call` [INFERRED]
- [[_maintain_partitions_task()]] - `calls` [EXTRACTED]
- [[tasks.py]] - `contains` [EXTRACTED]
- [[test_phase_g_audit_partition_db.py]] - `imports` [EXTRACTED]
- [[test_postgres_callbacks_ensure_list_archive_gzip_and_drop()]] - `calls` [EXTRACTED]
- [[test_postgres_callbacks_reject_invalid_partition_names()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_14