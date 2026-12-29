---
source_file: "apps/api/tests/unit/test_phase9_role_scope_boundary.py"
type: "code"
community: "Community 36"
location: "L15"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_36
---

# _setup()

## Connections
- [[dot-__init__()_19]] - `calls` [EXTRACTED]
- [[dot-__init__()_14]] - `calls` [EXTRACTED]
- [[dot-__init__()_13]] - `calls` [EXTRACTED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[LocalOIDCDevStub]] - `uses` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `uses` [INFERRED]
- [[Settings]] - `calls` [EXTRACTED]
- [[TestClient_5]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_phase9_role_scope_boundary.py]] - `contains` [EXTRACTED]
- [[test_rep_can_approve_draft_with_read_scope_but_viewer_cannot_even_with_privileged_scope()]] - `calls` [EXTRACTED]
- [[test_steward_role_is_sufficient_without_privileged_scope_and_roles_propagate()]] - `calls` [EXTRACTED]
- [[test_unknown_roles_are_filtered_and_missing_roles_default_to_viewer()]] - `calls` [EXTRACTED]
- [[test_viewer_cannot_exercise_privileged_scopes_even_when_token_contains_them()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_36