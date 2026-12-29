---
source_file: "apps/api/app/workers/enqueue.py"
type: "code"
community: "Community 65"
location: "L164"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_65
---

# enqueue_cascade_unmerge_invalidation()

## Connections
- [[.test_enqueue_uses_sql_defer_without_commit_or_close()]] - `calls` [INFERRED]
- [[Any_20]] - `references` [EXTRACTED]
- [[Enqueue `ckg.cascade_unmerge_invalidation` atomically on the active AsyncSession]] - `rationale_for` [EXTRACTED]
- [[InvalidationEvent]] - `references` [EXTRACTED]
- [[defer_job_in_session()]] - `calls` [EXTRACTED]
- [[enqueue.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_65