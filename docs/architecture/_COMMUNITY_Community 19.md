---
type: community
cohesion: 0.10
members: 41
---

# Community 19

**Cohesion:** 0.10 - loosely connected
**Members:** 41 nodes

## Members
- [[dot-test_gstin_mod36_checksum_active_and_legacy_state_codes()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_p4_gold_fixture_structural_pan_compatibility_readonly()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_pan_cin_llpin_phone_and_legal_suffix_normalization()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[BlockingResult]] - code - apps/api/app/er/blocking.py
- [[CINResult]] - code - apps/api/app/er/normalizer.py
- [[Compute official GSTN Mod-36 check digit over the first 14 alphanumeric…]] - rationale - apps/api/app/er/normalizer.py
- [[Compute typed deterministic & trigram blocking keys, excluding supernode hubs.]] - rationale - apps/api/app/er/blocking.py
- [[Convert snake_case to camelCase including digit boundaries (e.g. stale_over_90d…]] - rationale - apps/api/app/graph/contracts.py
- [[GSTINResult]] - code - apps/api/app/er/normalizer.py
- [[Generate deduplicated candidate xref pairs via smart blocking with supernode…]] - rationale - apps/api/app/er/blocking.py
- [[Indian statutory identifier normalizer (GSTIN, PAN, CINLLPIN, +91 E.164, legal…]] - rationale - apps/api/app/er/normalizer.py
- [[Lowercase and validate basic email syntax; return None when invalid.]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize Indian company names and separate canonical legal suffixes from the…]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize Indian mobilelandline numbers into +91 E.164 format.]] - rationale - apps/api/app/er/normalizer.py
- [[NormalizedCompanyName]] - code - apps/api/app/er/normalizer.py
- [[PANResult]] - code - apps/api/app/er/normalizer.py
- [[Parse a 21-character Indian MCA CIN (or 7-char LLPIN).]] - rationale - apps/api/app/er/normalizer.py
- [[PhoneResult]] - code - apps/api/app/er/normalizer.py
- [[Return the embedded 10-char PAN from a valid GSTIN, or None if invalid.]] - rationale - apps/api/app/er/normalizer.py
- [[Smart blocking, supernode hub isolation, and non-identifying shared-email…]] - rationale - apps/api/app/er/blocking.py
- [[SupernodeNotice]] - code - apps/api/app/er/blocking.py
- [[TestIndianStatutoryNormalizer]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Validate and parse a 10-character Indian Permanent Account Number (PAN).]] - rationale - apps/api/app/er/normalizer.py
- [[Validate and parse a 15-character GSTIN, extracting state code, legacy…]] - rationale - apps/api/app/er/normalizer.py
- [[_name_trigrams()]] - code - apps/api/app/er/blocking.py
- [[_validate_and_normalize_row()]] - code - apps/api/app/ingestion/customer_service.py
- [[blocking.py]] - code - apps/api/app/er/blocking.py
- [[build_blocking_keys()]] - code - apps/api/app/er/blocking.py
- [[canonicalize_company_name()]] - code - apps/api/app/er/normalizer.py
- [[compute_gstin_check_digit()]] - code - apps/api/app/er/normalizer.py
- [[dataclasses]] - concept
- [[extract_pan_from_gstin()]] - code - apps/api/app/er/normalizer.py
- [[generate_candidate_pairs()]] - code - apps/api/app/er/blocking.py
- [[normalize_email()]] - code - apps/api/app/er/normalizer.py
- [[normalize_indian_phone()]] - code - apps/api/app/er/normalizer.py
- [[normalizer.py]] - code - apps/api/app/er/normalizer.py
- [[parse_cin()]] - code - apps/api/app/er/normalizer.py
- [[re]] - concept
- [[to_camel()]] - code - apps/api/app/graph/contracts.py
- [[validate_gstin()]] - code - apps/api/app/er/normalizer.py
- [[validate_pan()]] - code - apps/api/app/er/normalizer.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_19
SORT file.name ASC
```

## Connections to other communities
- 26 edges to [[_COMMUNITY_Community 18]]
- 19 edges to [[_COMMUNITY_Community 22]]
- 18 edges to [[_COMMUNITY_Community 31]]
- 16 edges to [[_COMMUNITY_Community 69]]
- 12 edges to [[_COMMUNITY_Community 45]]
- 5 edges to [[_COMMUNITY_Community 5]]
- 5 edges to [[_COMMUNITY_Community 4]]
- 4 edges to [[_COMMUNITY_Community 29]]
- 3 edges to [[_COMMUNITY_Community 27]]
- 2 edges to [[_COMMUNITY_Community 34]]
- 2 edges to [[_COMMUNITY_Community 24]]
- 1 edge to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 39]]
- 1 edge to [[_COMMUNITY_Community 25]]
- 1 edge to [[_COMMUNITY_Community 23]]
- 1 edge to [[_COMMUNITY_Community 36]]
- 1 edge to [[_COMMUNITY_Community 38]]
- 1 edge to [[_COMMUNITY_Community 42]]
- 1 edge to [[_COMMUNITY_Community 8]]

## Top bridge nodes
- [[dataclasses]] - degree 14, connects to 10 communities
- [[blocking.py]] - degree 25, connects to 7 communities
- [[re]] - degree 23, connects to 7 communities
- [[normalizer.py]] - degree 22, connects to 5 communities
- [[validate_gstin()]] - degree 18, connects to 5 communities