---
source_file: "apps/api/app/er/blocking.py"
type: "code"
community: "Community 18"
location: "L92"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_18
---

# EntityRecord

## Connections
- [[dot-match_records()]] - `references` [EXTRACTED]
- [[dot-register_record()]] - `references` [EXTRACTED]
- [[dot-score_pair()]] - `references` [EXTRACTED]
- [[ClusterSnapshot]] - `uses` [INFERRED]
- [[EntityCluster]] - `uses` [INFERRED]
- [[EntityMatcher]] - `uses` [INFERRED]
- [[Normalized candidate entity shard entering blocking, matching, and resolution.]] - `rationale_for` [EXTRACTED]
- [[ResolutionRegistry]] - `uses` [INFERRED]
- [[_account_to_entity_record()]] - `calls` [EXTRACTED]
- [[_effective_pan()]] - `uses` [INFERRED]
- [[_make_record()]] - `calls` [EXTRACTED]
- [[blocking.py]] - `contains` [EXTRACTED]
- [[build_blocking_keys()]] - `references` [EXTRACTED]
- [[customer_service.py]] - `imports` [EXTRACTED]
- [[er__init__.py]] - `imports` [EXTRACTED]
- [[generate_candidate_pairs()]] - `references` [EXTRACTED]
- [[generate_candidate_pairs_duckdb()]] - `uses` [INFERRED]
- [[ingest_customer_content()]] - `calls` [EXTRACTED]
- [[link_records_with_splink()]] - `uses` [INFERRED]
- [[matcher.py]] - `imports` [EXTRACTED]
- [[resolution.py]] - `imports` [EXTRACTED]
- [[resolve_survivorship()]] - `uses` [INFERRED]
- [[run_entity_resolution()]] - `calls` [EXTRACTED]
- [[tasks.py]] - `imports` [EXTRACTED]
- [[test_ingestion_and_er.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_18