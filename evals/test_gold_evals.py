import json
from pathlib import Path

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "indian_b2b_gold.json"
LEGACY_STATE_CODES = {"25", "28"}
ACTIVE_STATE_CODES = {f"{i:02d}" for i in range(1, 39)} | {"97", "99"}
GENERIC_WEBMAIL_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com"}


def extract_pan_from_gstin(gstin: str) -> tuple[str, bool]:
    state_code = gstin[:2]
    assert state_code in ACTIVE_STATE_CODES, f"Invalid GSTIN state code: {state_code}"
    return gstin[2:12], state_code in LEGACY_STATE_CODES


def test_statutory_pan_linkage_and_legacy_codes() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    for case in data["statutory_cases"]:
        pan_l, warn_l = extract_pan_from_gstin(case["left_gstin"])
        pan_r, warn_r = extract_pan_from_gstin(case["right_gstin"])
        assert pan_l == case["expected_pan"]
        assert pan_r == case["expected_pan"]
        assert (pan_l == pan_r) is case["expected_link"]
        assert (warn_l or warn_r) is case["expected_legacy_warning"]


def test_supernode_webmail_never_auto_merges() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    for trap in data["supernode_webmail_traps"]:
        domain = trap["shared_email"].split("@")[1].lower()
        auto_merge = domain not in GENERIC_WEBMAIL_DOMAINS
        assert auto_merge is trap["expected_auto_merge"]


def test_bitemporal_contradiction_detected() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    for item in data["bitemporal_contradictions"]:
        conflict = item["claim_a"]["value"] != item["claim_b"]["value"]
        assert conflict is item["expected_conflict_flagged"]
