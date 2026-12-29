---
type: community
cohesion: 0.29
members: 8
---

# Community 111

**Cohesion:** 0.29 - loosely connected
**Members:** 8 nodes

## Members
- [[Any_3]] - code
- [[Phase D1 RED tests structlog JSON correlation IDs, PII redaction, and…]] - rationale - apps/api/tests/unit/test_observability.py
- [[Structlog processor redacting secret and PII fields before JSON serialization.]] - rationale - apps/api/app/core/observability.py
- [[asyncio_2]] - code
- [[redact_sensitive_fields()]] - code - apps/api/app/core/observability.py
- [[test_observability.py]] - code - apps/api/tests/unit/test_observability.py
- [[test_pii_and_secret_redaction_processor()]] - code - apps/api/tests/unit/test_observability.py
- [[test_request_id_propagation_and_prometheus_metrics_endpoint()]] - code - apps/api/tests/unit/test_observability.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_111
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Community 8]]
- 1 edge to [[_COMMUNITY_Community 72]]
- 1 edge to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 55]]

## Top bridge nodes
- [[test_observability.py]] - degree 8, connects to 3 communities
- [[redact_sensitive_fields()]] - degree 6, connects to 2 communities
- [[test_request_id_propagation_and_prometheus_metrics_endpoint()]] - degree 3, connects to 1 community