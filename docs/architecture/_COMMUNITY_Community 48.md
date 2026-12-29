---
type: community
cohesion: 0.13
members: 22
---

# Community 48

**Cohesion:** 0.13 - loosely connected
**Members:** 22 nodes

## Members
- [[.__init__()_9]] - code - apps/api/app/er/blocking.py
- [[.__init__()_10]] - code - apps/api/app/er/matcher.py
- [[.__init__()_11]] - code - apps/api/app/er/resolution.py
- [[.add_email()]] - code - apps/api/app/er/blocking.py
- [[.add_hub_domain()]] - code - apps/api/app/er/blocking.py
- [[.explicit_emails()]] - code - apps/api/app/er/blocking.py
- [[.is_academic_domain()]] - code - apps/api/app/er/blocking.py
- [[.is_generic_webmail()]] - code - apps/api/app/er/blocking.py
- [[.is_non_identifying_email()]] - code - apps/api/app/er/blocking.py
- [[.test_p4_gold_fixture_structural_pan_compatibility_readonly()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_pan_cin_llpin_phone_and_legal_suffix_normalization()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Extract normalized domain from a valid email or bare domain string.]] - rationale - apps/api/app/er/normalizer.py
- [[Lowercase and validate basic email syntax; return None when invalid.]] - rationale - apps/api/app/er/normalizer.py
- [[Normalize Indian mobilelandline numbers into +91 E.164 format.]] - rationale - apps/api/app/er/normalizer.py
- [[PhoneResult]] - code - apps/api/app/er/normalizer.py
- [[SharedEmailBlacklist]] - code - apps/api/app/er/blocking.py
- [[TestIndianStatutoryNormalizer]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Tracks generic webmail, role addresses, hub distributors, and dynamically blackl]] - rationale - apps/api/app/er/blocking.py
- [[_validate_and_normalize_row()]] - code - apps/api/app/ingestion/customer_service.py
- [[extract_email_domain()]] - code - apps/api/app/er/normalizer.py
- [[normalize_email()]] - code - apps/api/app/er/normalizer.py
- [[normalize_indian_phone()]] - code - apps/api/app/er/normalizer.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_48
SORT file.name ASC
```

## Connections to other communities
- 13 edges to [[_COMMUNITY_Community 38]]
- 11 edges to [[_COMMUNITY_Community 39]]
- 10 edges to [[_COMMUNITY_Community 21]]
- 9 edges to [[_COMMUNITY_Community 9]]
- 6 edges to [[_COMMUNITY_Community 26]]
- 3 edges to [[_COMMUNITY_Community 87]]
- 2 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 85]]
- 2 edges to [[_COMMUNITY_Community 3]]
- 1 edge to [[_COMMUNITY_Community 61]]
- 1 edge to [[_COMMUNITY_Community 101]]

## Top bridge nodes
- [[SharedEmailBlacklist]] - degree 30, connects to 6 communities
- [[extract_email_domain()]] - degree 15, connects to 5 communities
- [[_validate_and_normalize_row()]] - degree 12, connects to 4 communities
- [[normalize_email()]] - degree 10, connects to 4 communities
- [[normalize_indian_phone()]] - degree 8, connects to 4 communities