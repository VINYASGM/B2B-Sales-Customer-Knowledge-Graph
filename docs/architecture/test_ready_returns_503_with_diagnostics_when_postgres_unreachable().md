---
source_file: "apps/api/tests/unit/test_readiness_and_migrations.py"
type: "code"
community: "Community 3"
location: "L43"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_ready_returns_503_with_diagnostics_when_postgres_unreachable()

## Connections
- [[_db_fail()]] - `indirect_call` [INFERRED]
- [[_tei_ok()]] - `indirect_call` [INFERRED]
- [[asyncio_12]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_readiness_and_migrations.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3