---
source_file: "apps/api/app/workflows/next_need_signals.py"
type: "code"
community: "Community 3"
location: "L80"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_3
---

# infer_account_next_needs()

## Connections
- [[.build_brief()]] - `calls` [INFERRED]
- [[AccountNeedInference]] - `references` [EXTRACTED]
- [[AccountRecord_11]] - `references` [EXTRACTED]
- [[Combine own orderbrowsing history, similar-customer patterns, and corroborated]] - `rationale_for` [EXTRACTED]
- [[NextNeedItem]] - `calls` [EXTRACTED]
- [[SourceObservation]] - `calls` [INFERRED]
- [[_days_since()]] - `calls` [EXTRACTED]
- [[_handle_tool_call()]] - `calls` [INFERRED]
- [[_industry_tokens()]] - `calls` [EXTRACTED]
- [[_ordered_categories()]] - `calls` [EXTRACTED]
- [[_ordered_hsn_prefixes()]] - `calls` [EXTRACTED]
- [[compute_corroboration()]] - `calls` [INFERRED]
- [[datetime_10]] - `references` [EXTRACTED]
- [[explain_next_need()]] - `calls` [INFERRED]
- [[explain_stage_and_industry()]] - `calls` [INFERRED]
- [[get_account_next_needs()]] - `calls` [INFERRED]
- [[list_inferred_signals()]] - `calls` [INFERRED]
- [[next_need_signals.py]] - `contains` [EXTRACTED]
- [[test_thin_evidence_account_outputs_explicit_unknown_state()]] - `calls` [INFERRED]
- [[test_weak_single_source_account_below_045_outputs_unknown()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_3