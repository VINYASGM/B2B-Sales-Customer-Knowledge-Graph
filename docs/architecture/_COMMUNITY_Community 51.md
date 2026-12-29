---
type: community
cohesion: 0.10
members: 21
---

# Community 51

**Cohesion:** 0.10 - loosely connected
**Members:** 21 nodes

## Members
- [[.__init__()_6]] - code - apps/api/app/core/observability.py
- [[.__init__()_28]] - code - apps/api/app/main.py
- [[.record_bounce_gate_block()]] - code - apps/api/app/core/observability.py
- [[.record_http_request()]] - code - apps/api/app/core/observability.py
- [[.record_llm_spend()]] - code - apps/api/app/core/observability.py
- [[.render_prometheus()]] - code - apps/api/app/core/observability.py
- [[ASGIApp]] - code
- [[Any_5]] - code
- [[Configure structlog JSON output with contextvars request IDs and secretPII reda]] - rationale - apps/api/app/core/observability.py
- [[Dependency-free Prometheus exposition registry for HTTP, LLM spend, and bounce-g]] - rationale - apps/api/app/core/observability.py
- [[MetricsRegistry]] - code - apps/api/app/core/observability.py
- [[Phase D1 RED tests structlog JSON correlation IDs, PII redaction, and Prometheu]] - rationale - apps/api/tests/unit/test_observability.py
- [[Structlog processor redacting secret and PII fields before JSON serialization.]] - rationale - apps/api/app/core/observability.py
- [[Structured JSON logging with PIIsecret redaction and lightweight Prometheus met]] - rationale - apps/api/app/core/observability.py
- [[_escape_label()]] - code - apps/api/app/core/observability.py
- [[configure_observability()]] - code - apps/api/app/core/observability.py
- [[observability.py]] - code - apps/api/app/core/observability.py
- [[redact_sensitive_fields()]] - code - apps/api/app/core/observability.py
- [[test_observability.py]] - code - apps/api/tests/unit/test_observability.py
- [[test_pii_and_secret_redaction_processor()]] - code - apps/api/tests/unit/test_observability.py
- [[test_request_id_propagation_and_prometheus_metrics_endpoint()]] - code - apps/api/tests/unit/test_observability.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_51
SORT file.name ASC
```

## Connections to other communities
- 3 edges to [[_COMMUNITY_Community 19]]
- 2 edges to [[_COMMUNITY_Community 97]]
- 1 edge to [[_COMMUNITY_Community 105]]
- 1 edge to [[_COMMUNITY_Community 92]]

## Top bridge nodes
- [[MetricsRegistry]] - degree 11, connects to 3 communities
- [[configure_observability()]] - degree 4, connects to 1 community
- [[test_observability.py]] - degree 4, connects to 1 community
- [[.__init__()_28]] - degree 3, connects to 1 community
- [[test_request_id_propagation_and_prometheus_metrics_endpoint()]] - degree 2, connects to 1 community