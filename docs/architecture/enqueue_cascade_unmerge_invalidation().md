---
source_file: "apps/api/app/workers/enqueue.py"
type: "code"
community: "Community 43"
location: "L164"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_43
---

# enqueue_cascade_unmerge_invalidation()

## Connections
- [[dot-test_enqueue_uses_sql_defer_without_commit_or_close()]] - `calls` [EXTRACTED]
- [[Any_19]] - `references` [EXTRACTED]
- [[Enqueue `ckg.cascade_unmerge_invalidation` atomically on the active…]] - `rationale_for` [EXTRACTED]
- [[InvalidationEvent]] - `uses` [INFERRED]
- [[defer_job_in_session()]] - `calls` [EXTRACTED]
- [[enqueue.py]] - `contains` [EXTRACTED]
- [[test_ingestion_and_er.py]] - `imports` [EXTRACTED]
- [[workers__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_43