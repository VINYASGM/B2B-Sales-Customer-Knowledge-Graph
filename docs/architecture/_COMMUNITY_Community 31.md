---
type: community
cohesion: 0.14
members: 30
---

# Community 31

**Cohesion:** 0.14 - loosely connected
**Members:** 30 nodes

## Members
- [[dot-__init__()_26]] - code - apps/api/app/er/blocking.py
- [[dot-__init__()_27]] - code - apps/api/app/er/matcher.py
- [[dot-__init__()_28]] - code - apps/api/app/er/resolution.py
- [[dot-add_email()]] - code - apps/api/app/er/blocking.py
- [[dot-add_hub_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-explicit_emails()]] - code - apps/api/app/er/blocking.py
- [[dot-is_academic_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-is_generic_webmail()]] - code - apps/api/app/er/blocking.py
- [[dot-is_hub_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-is_non_identifying_email()]] - code - apps/api/app/er/blocking.py
- [[dot-test_deterministic_pan_merge_and_conflicting_id_guard()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_generic_webmail_and_shared_role_email_never_auto_merge()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_optional_duckdb_and_splink_fail_loudly_when_not_installed()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_smart_blocking_reduces_comparisons_and_isolates_supernodes()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_survivorship_contested_banner_reversible_merge_split_and_sod()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_task_handlers_execute_end_to_end()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Deterministic anchor + Fellegi-Sunter probabilistic + rapidfuzz linkage engine.]] - rationale - apps/api/app/er/matcher.py
- [[EntityMatcher]] - code - apps/api/app/er/matcher.py
- [[Execute smart blocking, hybrid scoring, auto-merge, and possible_match queueing.]] - rationale - apps/api/app/workers/tasks.py
- [[Extract normalized domain from a valid email or bare domain string.]] - rationale - apps/api/app/er/normalizer.py
- [[Run in-process DuckDB SQL blocking join over normalized entity identifiers.…]] - rationale - apps/api/app/er/matcher.py
- [[SharedEmailBlacklist]] - code - apps/api/app/er/blocking.py
- [[TestBlockingMatchingAndResolution]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Tracks generic webmail, role addresses, hub distributors, and dynamically…]] - rationale - apps/api/app/er/blocking.py
- [[_fake_invalidator()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_make_gstin()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_make_record()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[extract_email_domain()]] - code - apps/api/app/er/normalizer.py
- [[generate_candidate_pairs_duckdb()]] - code - apps/api/app/er/matcher.py
- [[run_entity_resolution()]] - code - apps/api/app/workers/tasks.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_31
SORT file.name ASC
```

## Connections to other communities
- 26 edges to [[_COMMUNITY_Community 18]]
- 18 edges to [[_COMMUNITY_Community 19]]
- 12 edges to [[_COMMUNITY_Community 45]]
- 11 edges to [[_COMMUNITY_Community 69]]
- 6 edges to [[_COMMUNITY_Community 24]]
- 6 edges to [[_COMMUNITY_Community 22]]
- 3 edges to [[_COMMUNITY_Community 96]]
- 1 edge to [[_COMMUNITY_Community 23]]

## Top bridge nodes
- [[SharedEmailBlacklist]] - degree 23, connects to 5 communities
- [[extract_email_domain()]] - degree 19, connects to 5 communities
- [[EntityMatcher]] - degree 13, connects to 5 communities
- [[generate_candidate_pairs_duckdb()]] - degree 12, connects to 4 communities
- [[_make_gstin()]] - degree 10, connects to 4 communities