---
source_file: "apps/api/app/er/corroboration.py"
type: "code"
community: "Community 3"
location: "L36"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_3
---

# SourceObservation

## Connections
- [[AccountBriefPayload]] - `uses` [INFERRED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[AccountLookupHit]] - `uses` [INFERRED]
- [[AccountNeedInference]] - `uses` [INFERRED]
- [[CorroborationSummary_1]] - `uses` [INFERRED]
- [[NextNeedItem]] - `uses` [INFERRED]
- [[NextNeedSignalWorkflow]] - `uses` [INFERRED]
- [[_build_public_projects()]] - `calls` [INFERRED]
- [[compute_corroboration()]] - `references` [EXTRACTED]
- [[corroboration.py]] - `contains` [EXTRACTED]
- [[infer_account_next_needs()]] - `calls` [INFERRED]
- [[test_conflicting_sources_reduce_confidence_and_flag_disputed()]] - `calls` [INFERRED]
- [[test_corroboration_emits_plain_english_explanation_and_empty_unknown()]] - `calls` [INFERRED]
- [[test_independent_sources_boost_confidence()]] - `calls` [INFERRED]
- [[test_mirror_family_does_not_double_count()]] - `calls` [INFERRED]
- [[test_single_weak_source_flagged_uncertain()]] - `calls` [INFERRED]
- [[test_unreachable_source_applies_penalty_without_raising()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_3