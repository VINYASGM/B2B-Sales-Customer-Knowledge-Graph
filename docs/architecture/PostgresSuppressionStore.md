---
source_file: "apps/api/app/compliance/suppression.py"
type: "code"
community: "Community 35"
location: "L225"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_35
---

# PostgresSuppressionStore

## Connections
- [[dot-__init__()_53]] - `method` [EXTRACTED]
- [[dot-_bind_tenant()_5]] - `method` [EXTRACTED]
- [[dot-add_tombstone()]] - `method` [EXTRACTED]
- [[dot-evaluate_pre_send_bounce_gate()]] - `method` [EXTRACTED]
- [[dot-is_suppressed()_2]] - `method` [EXTRACTED]
- [[dot-is_tombstoned()_1]] - `method` [EXTRACTED]
- [[dot-list_suppressions()]] - `method` [EXTRACTED]
- [[dot-suppress()]] - `method` [EXTRACTED]
- [[PostgreSQL 17 RLS-scoped suppression and tombstone registry (00010006 schema).]] - `rationale_for` [EXTRACTED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[create_app()]] - `uses` [INFERRED]
- [[dpdp.py]] - `imports` [EXTRACTED]
- [[main.py]] - `imports` [EXTRACTED]
- [[suppression.py]] - `contains` [EXTRACTED]
- [[test_postgres_suppression_store_binds_rls_and_persists_entries()]] - `uses` [INFERRED]
- [[test_suppression_persistence.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_35