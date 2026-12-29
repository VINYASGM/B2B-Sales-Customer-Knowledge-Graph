---
type: community
cohesion: 0.10
members: 48
---

# Community 19

**Cohesion:** 0.10 - loosely connected
**Members:** 48 nodes

## Members
- [[dot-__init__()_16]] - code - apps/api/app/er/blocking.py
- [[dot-__init__()_17]] - code - apps/api/app/er/blocking.py
- [[dot-__init__()_18]] - code - apps/api/app/er/matcher.py
- [[dot-__init__()_19]] - code - apps/api/app/er/resolution.py
- [[dot-add_email()]] - code - apps/api/app/er/blocking.py
- [[dot-add_hub_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-explicit_emails()]] - code - apps/api/app/er/blocking.py
- [[dot-from_records()]] - code - apps/api/app/er/blocking.py
- [[dot-is_academic_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-is_generic_webmail()]] - code - apps/api/app/er/blocking.py
- [[dot-is_hub_domain()]] - code - apps/api/app/er/blocking.py
- [[dot-is_non_identifying_email()]] - code - apps/api/app/er/blocking.py
- [[dot-is_shared_ip()]] - code - apps/api/app/er/blocking.py
- [[dot-mark_shared()]] - code - apps/api/app/er/blocking.py
- [[dot-match_records()]] - code - apps/api/app/er/matcher.py
- [[dot-observe()]] - code - apps/api/app/er/blocking.py
- [[dot-register_record()]] - code - apps/api/app/er/resolution.py
- [[dot-score_pair()]] - code - apps/api/app/er/matcher.py
- [[dot-test_adjudicate_after_prior_merge_nested_split_and_contested_flag()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_deterministic_pan_merge_and_conflicting_id_guard()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_generic_webmail_and_shared_role_email_never_auto_merge()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_optional_duckdb_and_splink_fail_loudly_when_not_installed()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_smart_blocking_reduces_comparisons_and_isolates_supernodes()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_survivorship_contested_banner_reversible_merge_split_and_sod()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_task_handlers_execute_end_to_end()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Canonicalize IPv4IPv6 (unwrapping IPv4-mapped IPv6) via stdlib ipaddress.]] - rationale - apps/api/app/er/normalizer.py
- [[Deterministic anchor + Fellegi-Sunter probabilistic + rapidfuzz linkage engine.]] - rationale - apps/api/app/er/matcher.py
- [[EntityMatcher]] - code - apps/api/app/er/matcher.py
- [[EntityRecord]] - code - apps/api/app/er/blocking.py
- [[Execute smart blocking, hybrid scoring, auto-merge, and possible_match queueing.]] - rationale - apps/api/app/workers/tasks.py
- [[Normalized candidate entity shard entering blocking, matching, and resolution.]] - rationale - apps/api/app/er/blocking.py
- [[Phase 12 tests ER v2 addresses, Indian PINs, shared NAT IPs, and Gold ER pairs.]] - rationale - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[Run smart blocking + supernode isolation followed by hybrid pairwise scoring.]] - rationale - apps/api/app/er/matcher.py
- [[SharedEmailBlacklist]] - code - apps/api/app/er/blocking.py
- [[SharedIpRegistry]] - code - apps/api/app/er/blocking.py
- [[TestBlockingMatchingAndResolution]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Tracks generic webmail, role addresses, hub distributors, and dynamically…]] - rationale - apps/api/app/er/blocking.py
- [[Tracks shared NAT, office gateway, and ISP CGNAT IPs as supernode hubs excluded…]] - rationale - apps/api/app/er/blocking.py
- [[_fake_invalidator()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_make_gstin()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_make_record()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_to_entity()]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[normalize_ip()]] - code - apps/api/app/er/normalizer.py
- [[run_entity_resolution()]] - code - apps/api/app/workers/tasks.py
- [[test_er_gold_address_pin_and_shared_nat_ip_pairs()]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[test_phase12_er_address_ip.py]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[test_pin_only_match_never_auto_merges_alone()]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[test_shared_ip_registry_auto_detects_three_distinct_orgs()]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_19
SORT file.name ASC
```

## Connections to other communities
- 45 edges to [[_COMMUNITY_Community 12]]
- 24 edges to [[_COMMUNITY_Community 26]]
- 20 edges to [[_COMMUNITY_Community 56]]
- 12 edges to [[_COMMUNITY_Community 43]]
- 8 edges to [[_COMMUNITY_Community 14]]
- 7 edges to [[_COMMUNITY_Community 7]]
- 5 edges to [[_COMMUNITY_Community 96]]
- 4 edges to [[_COMMUNITY_Community 51]]
- 3 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 42]]

## Top bridge nodes
- [[EntityRecord]] - degree 32, connects to 8 communities
- [[EntityMatcher]] - degree 20, connects to 7 communities
- [[SharedEmailBlacklist]] - degree 23, connects to 5 communities
- [[dot-score_pair()]] - degree 26, connects to 4 communities
- [[SharedIpRegistry]] - degree 17, connects to 4 communities