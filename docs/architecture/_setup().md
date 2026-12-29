---
source_file: "apps/api/tests/unit/test_phase9_role_scope_boundary.py"
type: "code"
community: "Community 111"
location: "L16"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_111
---

# _setup()

## Connections
- [[InMemoryGraphRepository]] - `references` [EXTRACTED]
- [[LocalOIDCDevStub]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `references` [EXTRACTED]
- [[TestClient_3]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_phase9_role_scope_boundary.py]] - `contains` [EXTRACTED]
- [[test_rep_can_approve_draft_with_read_scope_but_viewer_cannot_even_with_privileged_scope()]] - `calls` [EXTRACTED]
- [[test_steward_role_is_sufficient_without_privileged_scope_and_roles_propagate()]] - `calls` [EXTRACTED]
- [[test_unknown_roles_are_filtered_and_missing_roles_default_to_viewer()]] - `calls` [EXTRACTED]
- [[test_viewer_cannot_exercise_privileged_scopes_even_when_token_contains_them()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_111