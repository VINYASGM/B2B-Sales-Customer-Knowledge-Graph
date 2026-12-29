---
source_file: "apps/api/tests/unit/test_workflows_and_mcp.py"
type: "code"
community: "Community 13"
location: "L1247"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# test_step12_stateless_mcp_oauth_rls_readonly_tools_and_pseudonymous_audit()

## Connections
- [[AuditEvent_1]] - `uses` [INFERRED]
- [[AuthContext]] - `calls` [EXTRACTED]
- [[InsufficientScopeError]] - `calls` [EXTRACTED]
- [[InvalidTokenError]] - `calls` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[list_events()]] - `contains` [EXTRACTED]
- [[record()]] - `contains` [EXTRACTED]
- [[test_workflows_and_mcp.py]] - `contains` [EXTRACTED]
- [[verify_bearer()_1]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_13