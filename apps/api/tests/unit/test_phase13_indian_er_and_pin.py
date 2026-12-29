"""Phase 13 TDD tests: Indian naming transliteration, B2B abbreviations, phonetic blocking, and resilient PIN repair."""
from __future__ import annotations

import asyncio

import pytest

from app.er.blocking import EntityRecord, build_blocking_keys
from app.er.matcher import EntityMatcher
from app.er.normalizer import (
    PIN_PREFIX2_REGIONS,
    PIN_PREFIX3_DISTRICTS,
    canonicalize_company_name,
    phonetic_company_key,
    resolve_indian_pin_location,
    transliterate_indian_name,
)
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    ContestedClusterInfo,
    DraftOutreach,
    HierarchyInfo,
    PostalAddress,
)
from app.workflows.territory_query import TerritoryQueryWorkflow, TerritoryStructuredFilters


def _rec(
    xref_id: str,
    name: str,
    *,
    city: str | None = None,
    pin_codes: tuple[str, ...] = (),
    domain: str | None = None,
    phone: str | None = None,
    pan: str | None = None,
    gstin: str | None = None,
) -> EntityRecord:
    return EntityRecord(
        xref_id=xref_id,
        tenant_id="tenant-demo",
        source_system="crm",
        source_record_id=xref_id,
        episode_id=f"ep-{xref_id}",
        name=name,
        city=city,
        pin_codes=pin_codes,
        domain=domain,
        phone=phone,
        pan=pan,
        gstin=gstin,
    )


def _account(
    acc_id: str,
    name: str,
    *,
    city: str,
    pin_code: str,
    district: str = "",
    state: str = "Maharashtra",
    state_code: str = "27",
) -> AccountRecord:
    return AccountRecord(
        id=acc_id,
        name=name,
        industry="Industrial Automation",
        region=f"{city}, {state}",
        owner="Rohan Kulkarni",
        arr_inr_lakhs=18.5,
        hierarchy=HierarchyInfo(
            commercial_group=name,
            legal_entity=name,
            pan="AABCB4821K",
            gstin=f"{state_code}AABCB4821K1ZQ",
            site_name=city,
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        draft_outreach=DraftOutreach(
            subject="Check-in",
            body="Hello",
            target_stakeholder_id="stk-1",
        ),
        addresses=[
            PostalAddress(
                street="Plot 10 MIDC",
                city=city,
                district=district,
                state=state,
                state_code=state_code,
                pin_code=pin_code,
                address_kind="shipping",
            )
        ],
    )


def test_legal_suffix_variants_canonicalize_equally() -> None:
    variants = [
        "M/s. Laxmi Precision Engg. Pvt Ltd",
        "Laxmi Precision Engineering Private Limited",
        "LAXMI PRECISION ENGG P. LTD.",
        "Laxmi Precision Engg. (P) Ltd.",
    ]
    cores = {canonicalize_company_name(v).core_name for v in variants}
    assert cores == {"laxmi precision engineering"}
    forms = {canonicalize_company_name(v).legal_form for v in variants}
    assert forms == {"PRIVATE_LIMITED"}

    opc_a = canonicalize_company_name("Nova Robotics (OPC) Pvt. Ltd.")
    opc_b = canonicalize_company_name("Nova Robotics OPC Private Limited")
    assert opc_a.core_name == opc_b.core_name == "nova robotics"
    assert opc_a.legal_form == opc_b.legal_form == "OPC_PRIVATE_LIMITED"

    llp_a = canonicalize_company_name("M/s Kaveri Auto. Sys. LLP")
    llp_b = canonicalize_company_name("Kaveri Automotive Systems LLP.")
    assert llp_a.core_name == llp_b.core_name == "kaveri automotive systems"
    assert llp_a.legal_form == llp_b.legal_form == "LLP"


@pytest.mark.parametrize(
    ("left_name", "right_name"),
    [
        ("Laxmi Engineering Pvt Ltd", "Lakshmi Engineering Private Limited"),
        ("Shri Ganesh Tech", "Shree Ganesh Technologies"),
        ("Sri Ganesh Industries", "Shri Ganesh Inds."),
        ("Vishnu Electricals LLP", "Bishnu Elec. LLP"),
        ("Bharat Manufacturing Co.", "Bharath Mfg. Company"),
        ("Phadke Solutions", "Fadke Sol."),
        ("Vikram Enterprises", "Wikram Ent."),
        ("Sree Ganesh Motors", "Sri Ganesh Motors"),
        ("Aarav Toolings", "Aarav Tuulings"),
    ],
)
def test_indian_transliteration_and_phonetic_key_match(left_name: str, right_name: str) -> None:
    assert transliterate_indian_name(left_name) == transliterate_indian_name(right_name)
    assert phonetic_company_key(left_name) == phonetic_company_key(right_name)


@pytest.mark.parametrize(
    ("abbr_name", "full_name"),
    [
        ("Apex Engg. Works", "Apex Engineering Works"),
        ("Deccan Mfg. Inds.", "Deccan Manufacturing Industries"),
        ("Kaveri Ind. Tech.", "Kaveri Industries Technologies"),
        ("Sahyadri Auto. Elec.", "Sahyadri Automotive Electricals"),
        ("Orion Sys. Ent. Sol.", "Orion Systems Enterprises Solutions"),
        ("Trident Controls BLR", "Trident Controls Bengaluru"),
        ("Westline Hydraulics BOM", "Westline Hydraulics Mumbai"),
        ("Surya Drives PNQ", "Surya Drives Pune"),
        ("Nizam Robotics HYD", "Nizam Robotics Hyderabad"),
        ("Coromandel Sensors MAA", "Coromandel Sensors Chennai"),
    ],
)
def test_b2b_abbreviations_and_city_codes_expand(abbr_name: str, full_name: str) -> None:
    assert canonicalize_company_name(abbr_name).core_name == canonicalize_company_name(full_name).core_name
    assert phonetic_company_key(abbr_name) == phonetic_company_key(full_name)


def test_phonetic_blocking_and_distinct_brand_false_merge_guard() -> None:
    a = _rec("a1", "Laxmi Engg. Pvt Ltd", city="Pune", domain="laxmiengg.in")
    b = _rec("b1", "M/s Lakshmi Engineering (P) Ltd.", city="Pune", domain="laxmiengg.in")
    keys_a = build_blocking_keys(a)
    keys_b = build_blocking_keys(b)
    ph_a = {k for k in keys_a if k.startswith("phonetic:")}
    ph_b = {k for k in keys_b if k.startswith("phonetic:")}
    assert ph_a and ph_a == ph_b

    matcher = EntityMatcher()
    same_score = matcher.score_pair(a, b)
    assert same_score.decision in {"AUTO_MERGE", "POSSIBLE_MATCH"}
    assert any(f.field_name == "phonetic_name" for f in same_score.features)

    # Distinct unrelated core brands sharing generic prefix/descriptor MUST yield NO_MATCH
    ganesh = _rec("g1", "Sri Ganesh Engineering Pvt Ltd", city="Pune", pin_codes=("411026",))
    balaji = _rec("g2", "Sri Balaji Engineering Pvt Ltd", city="Pune", pin_codes=("411026",))
    distinct_score = matcher.score_pair(ganesh, balaji)
    assert distinct_score.decision == "NO_MATCH", f"False merge risk: {distinct_score}"


def test_valid_indian_pins_resolve_deterministically() -> None:
    assert "411" in PIN_PREFIX3_DISTRICTS
    assert "41" in PIN_PREFIX2_REGIONS
    expectations = [
        ("411026", "Pune", "Maharashtra", "411", "41"),
        ("560058", "Bengaluru", "Karnataka", "560", "56"),
        ("600058", "Chennai", "Tamil Nadu", "600", "60"),
        ("500037", "Hyderabad", "Telangana", "500", "50"),
        ("380015", "Ahmedabad", "Gujarat", "380", "38"),
    ]
    for pin, dist_sub, state, p3, p2 in expectations:
        res = resolve_indian_pin_location(pin)
        assert res.pin_code == pin
        assert res.district is not None and dist_sub.lower() in res.district.lower()
        assert res.state == state
        assert res.prefix3 == p3
        assert res.prefix2 == p2
        assert res.postal_region is not None
        assert res.repaired_from_typo is False
        assert res.confidence_penalty == 0.0
        assert res.warning is None


def test_one_digit_typo_pin_repairs_with_penalty_and_warning() -> None:
    # Against known PINs (411029 vs 411026, and 411926 vs 411026)
    r_known_last = resolve_indian_pin_location("411029", city_hint="Pune", known_pins=("411026",))
    assert r_known_last.repaired_from_typo is True
    assert r_known_last.pin_code == "411026"
    assert r_known_last.district == "Pune"
    assert r_known_last.state == "Maharashtra"
    assert r_known_last.confidence_penalty > 0.0
    assert r_known_last.warning is not None

    r_known_mid = resolve_indian_pin_location("411926", known_pins=("411026",))
    assert r_known_mid.repaired_from_typo is True
    assert r_known_mid.pin_code == "411026"
    assert r_known_mid.district == "Pune"
    assert r_known_mid.state == "Maharashtra"
    assert r_known_mid.confidence_penalty > 0.0
    assert r_known_mid.warning is not None

    # Against city_hint prefix alone (419026 -> 411026 for Pune, Hamming diff 1 on prefix)
    r_city = resolve_indian_pin_location("419026", city_hint="Pune")
    assert r_city.repaired_from_typo is True
    assert r_city.pin_code == "411026"
    assert r_city.district == "Pune"
    assert r_city.state == "Maharashtra"
    assert r_city.confidence_penalty > 0.0
    assert r_city.warning is not None


@pytest.mark.parametrize(
    ("raw_pin", "city_hint", "known_pins"),
    [
        ("011026", "Delhi", ()),
        ("911026", "Pune", ()),
        ("499026", "Pune", ()),
        ("488926", None, ("411026",)),
        ("abc123", "Pune", ()),
        ("4110", "Pune", ()),
    ],
)
def test_invalid_or_multi_diff_pins_fail_closed(
    raw_pin: str,
    city_hint: str | None,
    known_pins: tuple[str, ...],
) -> None:
    res = resolve_indian_pin_location(raw_pin, city_hint=city_hint, known_pins=known_pins)
    assert res.district is None
    assert res.pin_code is None
    assert res.repaired_from_typo is False
    assert res.warning is not None


def test_matcher_soft_postal_district_corroboration_never_auto_merges_alone() -> None:
    matcher = EntityMatcher()
    left = _rec("m1", "Alpha Motors", city="Pune", pin_codes=("411026",))
    right = _rec("m2", "Omega Foundry", city="Pune", pin_codes=("411019",))
    score = matcher.score_pair(left, right)
    assert score.decision == "NO_MATCH"
    assert any(f.field_name == "postal_district" and f.status == "partial" for f in score.features)


def test_territory_query_matches_district_despite_one_digit_pin_typo() -> None:
    acc_typo = _account(
        "acc-typo",
        "Sahyadri Controls Pvt Ltd",
        city="Pune",
        pin_code="419026",  # 1-digit prefix typo for 411026
        district="",
        state="Maharashtra",
        state_code="27",
    )
    acc_other = _account(
        "acc-other",
        "Coromandel Drives Pvt Ltd",
        city="Chennai",
        pin_code="600058",
        district="Chennai",
        state="Tamil Nadu",
        state_code="33",
    )
    wf = TerritoryQueryWorkflow()
    result = asyncio.run(
        wf.execute(
            accounts=[acc_typo, acc_other],
            query="",
            filters=TerritoryStructuredFilters(district="Pune"),
        )
    )
    assert result.total_count == 1
    assert result.results[0].id == "acc-typo"
    assert result.ranked_rows[0].district == "Pune"
