---
source_file: "apps/api/app/workflows/account_brief.py"
type: "code"
community: "Community 86"
location: "L338"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_86
---

# AccountBriefWorkflow

## Connections
- [[.__init__()_30]] - `method` [EXTRACTED]
- [[.build_brief()]] - `method` [EXTRACTED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[BomCheckPart]] - `uses` [INFERRED]
- [[BomCheckRequest]] - `uses` [INFERRED]
- [[CamelModel]] - `uses` [INFERRED]
- [[CheckCoverageState]] - `uses` [INFERRED]
- [[ClaimItem]] - `uses` [INFERRED]
- [[CoverageCheck]] - `uses` [INFERRED]
- [[CreateAccountRequest]] - `uses` [INFERRED]
- [[CreateNoteRequest]] - `uses` [INFERRED]
- [[CreateSnapshotRequest]] - `uses` [INFERRED]
- [[CustomEntityRecord]] - `uses` [INFERRED]
- [[EpistemicKind_1]] - `uses` [INFERRED]
- [[EvidenceReviewRequest]] - `uses` [INFERRED]
- [[GraphNodeData_1]] - `uses` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[ModelTier]] - `uses` [INFERRED]
- [[SemanticSearchRequest]] - `uses` [INFERRED]
- [[SemanticSearchResponse]] - `uses` [INFERRED]
- [[SourceObservation]] - `uses` [INFERRED]
- [[Synthesizes evidence-backed briefs combining pruned PPR graph walks and raw text]] - `rationale_for` [EXTRACTED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[_TimeoutProvider]] - `uses` [INFERRED]
- [[account_brief.py]] - `contains` [EXTRACTED]
- [[create_app()]] - `references` [EXTRACTED]
- [[main()_11]] - `calls` [INFERRED]
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - `calls` [INFERRED]
- [[test_ai_inference_claims_lookalikes_and_coach_expose_plain_english_explanations()]] - `calls` [INFERRED]
- [[test_step7_account_brief_citations_fire_breaker_fallback_and_disclosures()]] - `calls` [INFERRED]
- [[test_thin_evidence_account_outputs_explicit_unknown_state()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_86