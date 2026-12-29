---
source_file: "apps/api/app/mcp/auth.py"
type: "code"
community: "Community 4"
location: "L33"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_4
---

# InMemoryAuditLogger

## Connections
- [[.__init__()_29]] - `method` [EXTRACTED]
- [[.list_events()_2]] - `method` [EXTRACTED]
- [[.record()_2]] - `method` [EXTRACTED]
- [[AuditEvent_1]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[In-memory pseudonymous audit recorder used until P1 Postgres security_audit_logs]] - `rationale_for` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[mcp__init__.py]] - `imports` [EXTRACTED]
- [[mcpauth.py]] - `contains` [EXTRACTED]
- [[test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit()]] - `calls` [INFERRED]
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - `calls` [INFERRED]
- [[test_stewardship_audit_endpoint_pagination_and_tenant_isolation_in_memory()]] - `calls` [INFERRED]
- [[test_unauthorized_rollback_and_audit_preservation_in_memory()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_4