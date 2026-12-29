---
source_file: "apps/api/app/core/db.py"
type: "code"
community: "Community 56"
location: "L22"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_56
---

# RLSContext

## Connections
- [[.territories_csv()]] - `method` [EXTRACTED]
- [[.to_rls_context()]] - `references` [EXTRACTED]
- [[AuthenticatedPrincipal]] - `uses` [INFERRED]
- [[LocalOIDCDevStub]] - `uses` [INFERRED]
- [[OIDCResourceServer]] - `uses` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `uses` [INFERRED]
- [[PolicyEvaluator]] - `uses` [INFERRED]
- [[PostgresAuditLogger]] - `uses` [INFERRED]
- [[PostgresGraphRepository]] - `uses` [INFERRED]
- [[Settings]] - `uses` [INFERRED]
- [[Transaction-scoped Row-Level Security parameters set via SET LOCAL.]] - `rationale_for` [EXTRACTED]
- [[apply_rls_context()]] - `references` [EXTRACTED]
- [[build_rls_set_local_statements()]] - `references` [EXTRACTED]
- [[db.py]] - `contains` [EXTRACTED]
- [[get_rls_session()]] - `references` [EXTRACTED]
- [[test_apply_rls_context_rejects_empty_tenant_id()]] - `calls` [INFERRED]
- [[test_rls_context_set_local_and_steward_bypass()]] - `indirect_call` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_56