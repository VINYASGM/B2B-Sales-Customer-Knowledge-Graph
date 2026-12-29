---
source_file: "apps/api/tests/unit/test_readiness_and_migrations.py"
type: "code"
community: "Community 75"
location: "L1"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_75
---

# test_readiness_and_migrations.py

## Connections
- [[Phase A1 RED tests health liveness, ready dependency probe, and migrate.sh…]] - `rationale_for` [EXTRACTED]
- [[create_app()]] - `imports` [EXTRACTED]
- [[httpx]] - `imports_from` [EXTRACTED]
- [[main.py]] - `imports_from` [EXTRACTED]
- [[pathlib]] - `imports_from` [EXTRACTED]
- [[pytest]] - `imports` [EXTRACTED]
- [[test_health_remains_lightweight_liveness_when_dependencies_fail()]] - `contains` [EXTRACTED]
- [[test_migrate_script_and_compose_service_contract()]] - `contains` [EXTRACTED]
- [[test_ready_returns_200_only_when_postgres_and_tei_are_healthy()]] - `contains` [EXTRACTED]
- [[test_ready_returns_503_with_diagnostics_when_postgres_unreachable()]] - `contains` [EXTRACTED]
- [[test_ready_returns_503_with_diagnostics_when_tei_unreachable()]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_75