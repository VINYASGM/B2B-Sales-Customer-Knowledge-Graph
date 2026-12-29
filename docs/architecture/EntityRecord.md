---
source_file: "apps/api/app/er/blocking.py"
type: "code"
community: "Community 63"
location: "L96"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_63
---

# EntityRecord

## Connections
- [[.from_records()]] - `references` [EXTRACTED]
- [[.match_records()]] - `references` [EXTRACTED]
- [[.register_record()]] - `references` [EXTRACTED]
- [[.score_pair()]] - `references` [EXTRACTED]
- [[ClusterSnapshot]] - `uses` [INFERRED]
- [[CustomerIngestionSummary]] - `uses` [INFERRED]
- [[EntityCluster]] - `uses` [INFERRED]
- [[EntityMatcher]] - `uses` [INFERRED]
- [[FeatureContribution]] - `uses` [INFERRED]
- [[FieldConflict]] - `uses` [INFERRED]
- [[InvalidationEvent]] - `uses` [INFERRED]
- [[MatchScore]] - `uses` [INFERRED]
- [[MergeRecord]] - `uses` [INFERRED]
- [[Normalized candidate entity shard entering blocking, matching, and resolution.]] - `rationale_for` [EXTRACTED]
- [[NormalizedCustomerPreview]] - `uses` [INFERRED]
- [[OptionalDependencyError]] - `uses` [INFERRED]
- [[PossibleMatchItem]] - `uses` [INFERRED]
- [[RecordValidationError]] - `uses` [INFERRED]
- [[ResolutionRegistry]] - `uses` [INFERRED]
- [[SegregationOfDutiesError]] - `uses` [INFERRED]
- [[_account_to_entity_record()]] - `references` [EXTRACTED]
- [[_effective_pan()]] - `references` [EXTRACTED]
- [[_load_benchmark_records()]] - `references` [EXTRACTED]
- [[_make_record()]] - `references` [EXTRACTED]
- [[_rec()]] - `references` [EXTRACTED]
- [[_to_entity()]] - `references` [EXTRACTED]
- [[_to_entity()_1]] - `references` [EXTRACTED]
- [[blocking.py]] - `contains` [EXTRACTED]
- [[build_blocking_keys()]] - `references` [EXTRACTED]
- [[generate_candidate_pairs()]] - `references` [EXTRACTED]
- [[generate_candidate_pairs_duckdb()]] - `references` [EXTRACTED]
- [[ingest_customer_content()]] - `calls` [EXTRACTED]
- [[link_records_with_splink()]] - `references` [EXTRACTED]
- [[resolve_survivorship()]] - `references` [EXTRACTED]
- [[run_entity_resolution()]] - `calls` [INFERRED]
- [[run_proof()]] - `calls` [INFERRED]
- [[test_er_address_pin_and_shared_ip_gold_evals()]] - `calls` [INFERRED]
- [[test_pin_only_match_never_auto_merges_alone()]] - `calls` [EXTRACTED]
- [[test_shared_ip_registry_auto_detects_three_distinct_orgs()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_63