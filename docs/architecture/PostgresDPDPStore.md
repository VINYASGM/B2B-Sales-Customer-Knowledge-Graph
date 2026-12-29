---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 25"
location: "L526"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_25
---

# PostgresDPDPStore

## Connections
- [[dot-__init__()_24]] - `method` [EXTRACTED]
- [[dot-_bind_tenant()_3]] - `method` [EXTRACTED]
- [[dot-execute_erasure()]] - `method` [EXTRACTED]
- [[dot-find_personal_data_for_principal()]] - `method` [EXTRACTED]
- [[dot-list_erasures()]] - `method` [EXTRACTED]
- [[dot-list_grievances()]] - `method` [EXTRACTED]
- [[dot-list_notices()]] - `method` [EXTRACTED]
- [[dot-register_notice()]] - `method` [EXTRACTED]
- [[dot-resolve_grievance()]] - `method` [EXTRACTED]
- [[dot-schedule_erasure()]] - `method` [EXTRACTED]
- [[dot-submit_grievance()]] - `method` [EXTRACTED]
- [[PostgreSQL 17 RLS-scoped store for DPDP notices, grievances, and erasure jobs.]] - `rationale_for` [EXTRACTED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[compliance.py]] - `imports` [EXTRACTED]
- [[create_app()]] - `uses` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[dsr_lookup()]] - `uses` [INFERRED]
- [[execute_erasure()]] - `uses` [INFERRED]
- [[list_erasures()]] - `uses` [INFERRED]
- [[list_grievances()]] - `uses` [INFERRED]
- [[list_notices()]] - `uses` [INFERRED]
- [[main.py]] - `imports` [EXTRACTED]
- [[register_notice()]] - `uses` [INFERRED]
- [[resolve_grievance()]] - `uses` [INFERRED]
- [[schedule_erasure()]] - `uses` [INFERRED]
- [[submit_grievance()]] - `uses` [INFERRED]
- [[test_phase_g_erasure_purge.py]] - `imports` [EXTRACTED]
- [[test_postgres_dpdp_execute_erasure_purges_contacts_and_projections_atomically()]] - `uses` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - `uses` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_25