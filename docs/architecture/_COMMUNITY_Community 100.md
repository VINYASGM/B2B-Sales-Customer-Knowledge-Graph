---
type: community
cohesion: 0.25
members: 9
---

# Community 100

**Cohesion:** 0.25 - loosely connected
**Members:** 9 nodes

## Members
- [[Compute deterministic actionability, suppression, and conversion analytics.]] - rationale - apps/api/app/workflows/signal_analytics.py
- [[Signal-to-Meeting analytics & burn-budget calibration (FR-H7).]] - rationale - apps/api/app/workflows/signal_analytics.py
- [[SignalItem_4]] - code
- [[TDD tests for Signal-to-Meeting analytics & burn-budget endpoint.]] - rationale - apps/api/tests/unit/test_signal_analytics.py
- [[_auth()]] - code - apps/api/tests/unit/test_signal_analytics.py
- [[compute_signal_analytics()]] - code - apps/api/app/workflows/signal_analytics.py
- [[signal_analytics.py]] - code - apps/api/app/workflows/signal_analytics.py
- [[test_compute_signal_analytics_empty_and_populated()]] - code - apps/api/tests/unit/test_signal_analytics.py
- [[test_signal_analytics.py]] - code - apps/api/tests/unit/test_signal_analytics.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_100
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 16]]
- 1 edge to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 79]]

## Top bridge nodes
- [[compute_signal_analytics()]] - degree 6, connects to 2 communities
- [[test_signal_analytics.py]] - degree 5, connects to 2 communities
- [[test_compute_signal_analytics_empty_and_populated()]] - degree 4, connects to 1 community
- [[signal_analytics.py]] - degree 3, connects to 1 community
- [[_auth()]] - degree 3, connects to 1 community