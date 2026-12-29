---
type: community
cohesion: 0.10
members: 52
---

# Community 12

**Cohesion:** 0.10 - loosely connected
**Members:** 52 nodes

## Members
- [[dot-test_gstin_mod36_checksum_active_and_legacy_state_codes()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_p4_gold_fixture_structural_pan_compatibility_readonly()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_pan_cin_llpin_phone_and_legal_suffix_normalization()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[BlockingResult]] - code - apps/api/app/er/blocking.py
- [[CINResult]] - code - apps/api/app/er/normalizer.py
- [[Compute official GSTN Mod-36 check digit over the first 14 alphanumeric…]] - rationale - apps/api/app/er/normalizer.py
- [[Compute typed deterministic & trigram blocking keys, excluding supernode hubs.]] - rationale - apps/api/app/er/blocking.py
- [[Convert snake_case to camelCase including digit boundaries (e.g. stale_over_90d…]] - rationale - apps/api/app/graph/contracts.py
- [[Extract and validate a strict 6-digit Indian PIN code (first digit 1-9).]] - rationale - apps/api/app/er/normalizer.py
- [[Extract normalized domain from a valid email or bare domain string.]] - rationale - apps/api/app/er/normalizer.py
- [[GSTINResult]] - code - apps/api/app/er/normalizer.py
- [[Generate deduplicated candidate xref pairs via smart blocking with supernode…]] - rationale - apps/api/app/er/blocking.py
- [[Indian statutory identifier normalizer (GSTIN, PAN, CINLLPIN, +91 E.164, legal…]] - rationale - apps/api/app/er/normalizer.py
- [[Indian statutory normalizer, smart blocking, hybrid ER matcher, and reversible…]] - rationale - apps/api/app/er/__init__.py
- [[Lowercase and validate basic email syntax; return None when invalid.]] - rationale - apps/api/app/er/normalizer.py
- [[Match accounts by GSTINPANCIN, email or email domain, normalized Indian…]] - rationale - apps/api/app/workflows/account_brief.py
- [[Normalize Indian company names and separate canonical legal suffixes from the…]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize Indian mobilelandline numbers into +91 E.164 format.]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize an Indian industrial postal address for resilient street+PIN matching.]] - rationale - apps/api/app/er/normalizer.py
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
- [[_digits_only()]] - code - apps/api/app/workflows/account_brief.py
- [[_name_trigrams()]] - code - apps/api/app/er/blocking.py
- [[_validate_and_normalize_row()]] - code - apps/api/app/ingestion/customer_service.py
- [[blocking.py]] - code - apps/api/app/er/blocking.py
- [[build_blocking_keys()]] - code - apps/api/app/er/blocking.py
- [[canonicalize_company_name()]] - code - apps/api/app/er/normalizer.py
- [[compute_gstin_check_digit()]] - code - apps/api/app/er/normalizer.py
- [[er__init__.py]] - code - apps/api/app/er/__init__.py
- [[extract_email_domain()]] - code - apps/api/app/er/normalizer.py
- [[extract_pan_from_gstin()]] - code - apps/api/app/er/normalizer.py
- [[generate_candidate_pairs()]] - code - apps/api/app/er/blocking.py
- [[match_accounts_by_lookup()]] - code - apps/api/app/workflows/account_brief.py
- [[normalize_address()]] - code - apps/api/app/er/normalizer.py
- [[normalize_email()]] - code - apps/api/app/er/normalizer.py
- [[normalize_indian_phone()]] - code - apps/api/app/er/normalizer.py
- [[normalize_indian_pin()]] - code - apps/api/app/er/normalizer.py
- [[normalizer.py]] - code - apps/api/app/er/normalizer.py
- [[parse_cin()]] - code - apps/api/app/er/normalizer.py
- [[re]] - concept
- [[test_address_pin_and_ip_normalizers()]] - code - apps/api/tests/unit/test_phase12_er_address_ip.py
- [[to_camel()]] - code - apps/api/app/graph/contracts.py
- [[validate_gstin()]] - code - apps/api/app/er/normalizer.py
- [[validate_pan()]] - code - apps/api/app/er/normalizer.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_12
SORT file.name ASC
```

## Connections to other communities
- 45 edges to [[_COMMUNITY_Community 19]]
- 22 edges to [[_COMMUNITY_Community 56]]
- 22 edges to [[_COMMUNITY_Community 7]]
- 13 edges to [[_COMMUNITY_Community 43]]
- 12 edges to [[_COMMUNITY_Community 26]]
- 8 edges to [[_COMMUNITY_Community 39]]
- 8 edges to [[_COMMUNITY_Community 42]]
- 6 edges to [[_COMMUNITY_Community 20]]
- 5 edges to [[_COMMUNITY_Community 31]]
- 5 edges to [[_COMMUNITY_Community 52]]
- 3 edges to [[_COMMUNITY_Community 51]]
- 3 edges to [[_COMMUNITY_Community 4]]
- 2 edges to [[_COMMUNITY_Community 14]]
- 1 edge to [[_COMMUNITY_Community 6]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 64]]
- 1 edge to [[_COMMUNITY_Community 33]]
- 1 edge to [[_COMMUNITY_Community 28]]

## Top bridge nodes
- [[re]] - degree 31, connects to 9 communities
- [[normalizer.py]] - degree 31, connects to 8 communities
- [[blocking.py]] - degree 30, connects to 8 communities
- [[extract_email_domain()]] - degree 21, connects to 5 communities
- [[validate_gstin()]] - degree 20, connects to 5 communities