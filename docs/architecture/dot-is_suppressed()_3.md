---
source_file: "apps/api/app/compliance/suppression.py"
type: "code"
community: "Community 29"
location: "L372"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_29
---

# .is_suppressed()

## Connections
- [[dot-_bind_tenant()_2]] - `calls` [EXTRACTED]
- [[dot-evaluate_pre_send_bounce_gate()]] - `calls` [EXTRACTED]
- [[IdentifierType_2]] - `references` [EXTRACTED]
- [[PostgresSuppressionStore]] - `method` [EXTRACTED]
- [[SuppressionChannel_2]] - `references` [EXTRACTED]
- [[hash_identifier()]] - `calls` [EXTRACTED]
- [[test_postgres_suppression_store_binds_rls_and_persists_entries()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_29