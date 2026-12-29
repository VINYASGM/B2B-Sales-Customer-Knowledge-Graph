---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 13"
location: "L1363"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# .list_events()

## Connections
- [[AuditEvent_1]] - `calls` [EXTRACTED]
- [[PostgresAuditLogger]] - `method` [EXTRACTED]
- [[RLSContext]] - `calls` [EXTRACTED]
- [[_read()]] - `contains` [EXTRACTED]
- [[_run_sync()]] - `calls` [EXTRACTED]
- [[apply_rls_context()]] - `calls` [EXTRACTED]
- [[test_postgres_audit_logger_tenant_isolation_and_empty_history_mocked()]] - `calls` [INFERRED]
- [[test_postgres_audit_logger_write_then_read_mocked()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_13