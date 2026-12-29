---
source_file: "apps/api/tests/unit/test_stage3b_reversible_rollback.py"
type: "code"
community: "Community 13"
location: "L368"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# test_unauthorized_rollback_and_audit_preservation_in_memory()

## Connections
- [[dot-__init__()_10]] - `calls` [EXTRACTED]
- [[dot-__init__()_7]] - `calls` [EXTRACTED]
- [[AuthContext]] - `calls` [EXTRACTED]
- [[InMemoryAuditLogger]] - `uses` [INFERRED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[InsufficientScopeError]] - `calls` [EXTRACTED]
- [[TokenVerifier]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_stage3b_reversible_rollback.py]] - `contains` [EXTRACTED]
- [[verify_bearer()]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_13