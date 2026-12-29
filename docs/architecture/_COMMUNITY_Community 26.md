---
type: community
cohesion: 0.12
members: 29
---

# Community 26

**Cohesion:** 0.12 - loosely connected
**Members:** 29 nodes

## Members
- [[Fold Indian transliteration variants and B2B abbreviations into a deterministic]] - rationale - apps/api/app/er/normalizer.py
- [[Indian statutory identifier normalizer (GSTIN, PAN, CINLLPIN, +91 E.164, legal]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize Indian company names and separate canonical legal suffixes from the co]] - rationale - apps/api/app/er/normalizer.py
- [[NormalizedCompanyName]] - code - apps/api/app/er/normalizer.py
- [[Phase 13 TDD tests Indian naming transliteration, B2B abbreviations, phonetic b]] - rationale - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[PinLocationResult]] - code - apps/api/app/er/normalizer.py
- [[Resolve an Indian 6-digit PIN to DistrictStatePostal Region with 1-digit typo]] - rationale - apps/api/app/er/normalizer.py
- [[Return hyphen-joined phonetic key suitable for ER blocking and similarity compar]] - rationale - apps/api/app/er/normalizer.py
- [[Return phonetic non-generic core brand tokens to guard against false phonetic me]] - rationale - apps/api/app/er/normalizer.py
- [[_build_pin_result()]] - code - apps/api/app/er/normalizer.py
- [[_city_matches_entry()]] - code - apps/api/app/er/normalizer.py
- [[_fold_phonetic_token()]] - code - apps/api/app/er/normalizer.py
- [[_hamming_distance()]] - code - apps/api/app/er/normalizer.py
- [[_rec()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[canonicalize_company_name()]] - code - apps/api/app/er/normalizer.py
- [[core_brand_tokens()]] - code - apps/api/app/er/normalizer.py
- [[normalizer.py]] - code - apps/api/app/er/normalizer.py
- [[phonetic_company_key()]] - code - apps/api/app/er/normalizer.py
- [[resolve_indian_pin_location()]] - code - apps/api/app/er/normalizer.py
- [[test_b2b_abbreviations_and_city_codes_expand()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_indian_transliteration_and_phonetic_key_match()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_invalid_or_multi_diff_pins_fail_closed()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_legal_suffix_variants_canonicalize_equally()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_matcher_soft_postal_district_corroboration_never_auto_merges_alone()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_one_digit_typo_pin_repairs_with_penalty_and_warning()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_phase13_indian_er_and_pin.py]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_phonetic_blocking_and_distinct_brand_false_merge_guard()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[test_valid_indian_pins_resolve_deterministically()]] - code - apps/api/tests/unit/test_phase13_indian_er_and_pin.py
- [[transliterate_indian_name()]] - code - apps/api/app/er/normalizer.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_26
SORT file.name ASC
```

## Connections to other communities
- 8 edges to [[_COMMUNITY_Community 39]]
- 7 edges to [[_COMMUNITY_Community 38]]
- 6 edges to [[_COMMUNITY_Community 48]]
- 5 edges to [[_COMMUNITY_Community 63]]
- 4 edges to [[_COMMUNITY_Community 85]]
- 3 edges to [[_COMMUNITY_Community 57]]
- 1 edge to [[_COMMUNITY_Community 8]]
- 1 edge to [[_COMMUNITY_Community 9]]

## Top bridge nodes
- [[canonicalize_company_name()]] - degree 14, connects to 5 communities
- [[normalizer.py]] - degree 28, connects to 4 communities
- [[resolve_indian_pin_location()]] - degree 12, connects to 2 communities
- [[test_phase13_indian_er_and_pin.py]] - degree 12, connects to 2 communities
- [[phonetic_company_key()]] - degree 7, connects to 2 communities