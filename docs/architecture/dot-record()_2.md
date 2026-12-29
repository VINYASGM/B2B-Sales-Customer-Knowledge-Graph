---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 21"
location: "L1069"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_21
---

# .record()

## Connections
- [[AuditEvent_1]] - `references` [EXTRACTED]
- [[PostgresAuditLogger]] - `method` [EXTRACTED]
- [[RLSContext]] - `calls` [EXTRACTED]
- [[_run_sync()]] - `calls` [EXTRACTED]
- [[_write()]] - `contains` [EXTRACTED]
- [[apply_rls_context()]] - `calls` [EXTRACTED]
- [[test_postgres_audit_logger_tenant_isolation_and_empty_history_mocked()]] - `calls` [INFERRED]
- [[test_postgres_audit_logger_write_then_read_mocked()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_21