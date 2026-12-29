---
source_file: "apps/api/app/er/resolution.py"
type: "code"
community: "Community 21"
location: "L95"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_21
---

# InvalidationEvent

## Connections
- [[.adjudicate_match()]] - `references` [EXTRACTED]
- [[.merge_clusters()]] - `references` [EXTRACTED]
- [[.split_last_merge()]] - `references` [EXTRACTED]
- [[EntityRecord]] - `uses` [INFERRED]
- [[MatchScore]] - `uses` [INFERRED]
- [[SharedEmailBlacklist]] - `uses` [INFERRED]
- [[Version-bound invalidation event emitted on mergesplit (FR-M3, EC-5).]] - `rationale_for` [EXTRACTED]
- [[enqueue_cascade_unmerge_invalidation()]] - `references` [EXTRACTED]
- [[resolution.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_21