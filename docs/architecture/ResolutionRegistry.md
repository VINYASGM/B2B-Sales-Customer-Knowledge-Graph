---
source_file: "apps/api/app/er/resolution.py"
type: "code"
community: "Community 21"
location: "L182"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_21
---

# ResolutionRegistry

## Connections
- [[.__init__()_11]] - `method` [EXTRACTED]
- [[._has_pending_match()]] - `method` [EXTRACTED]
- [[._refresh_contested_flag()]] - `method` [EXTRACTED]
- [[._resolve_live_cluster_pair()]] - `method` [EXTRACTED]
- [[.adjudicate_match()]] - `method` [EXTRACTED]
- [[.enqueue_possible_match()]] - `method` [EXTRACTED]
- [[.flag_contested()]] - `method` [EXTRACTED]
- [[.list_pending_matches()]] - `method` [EXTRACTED]
- [[.merge_clusters()]] - `method` [EXTRACTED]
- [[.register_record()]] - `method` [EXTRACTED]
- [[.split_last_merge()]] - `method` [EXTRACTED]
- [[.test_adjudicate_after_prior_merge_nested_split_and_contested_flag()]] - `calls` [INFERRED]
- [[.test_enqueue_uses_sql_defer_without_commit_or_close()]] - `calls` [INFERRED]
- [[.test_survivorship_contested_banner_reversible_merge_split_and_sod()]] - `calls` [INFERRED]
- [[.test_task_handlers_execute_end_to_end()]] - `calls` [INFERRED]
- [[EntityRecord]] - `uses` [INFERRED]
- [[Manages clusters, possible_match queue, contested banners, and reversible merge]] - `rationale_for` [EXTRACTED]
- [[MatchScore]] - `uses` [INFERRED]
- [[SharedEmailBlacklist]] - `uses` [INFERRED]
- [[resolution.py]] - `contains` [EXTRACTED]
- [[run_entity_resolution()]] - `references` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_21