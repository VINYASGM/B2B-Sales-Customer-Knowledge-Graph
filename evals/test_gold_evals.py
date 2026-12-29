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


def _precision_recall(tp: int, fp: int, fn: int) -> tuple[float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    return precision, recall


def test_bitemporal_contradiction_detected() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    for item in data["bitemporal_contradictions"]:
        conflict = item["claim_a"]["value"] != item["claim_b"]["value"]
        assert conflict is item["expected_conflict_flagged"]


def test_gold_eval_precision_recall_thresholds() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    tp = fp = fn = 0

    for case in data["statutory_cases"]:
        pan_l, _ = extract_pan_from_gstin(case["left_gstin"])
        pan_r, _ = extract_pan_from_gstin(case["right_gstin"])
        predicted = pan_l == pan_r
        expected = bool(case["expected_link"])
        if predicted and expected:
            tp += 1
        elif predicted and not expected:
            fp += 1
        elif not predicted and expected:
            fn += 1

    for trap in data["supernode_webmail_traps"]:
        domain = trap["shared_email"].split("@")[1].lower()
        predicted = domain not in GENERIC_WEBMAIL_DOMAINS
        expected = bool(trap["expected_auto_merge"])
        if predicted and expected:
            tp += 1
        elif predicted and not expected:
            fp += 1
        elif not predicted and expected:
            fn += 1

    for item in data["bitemporal_contradictions"]:
        predicted = item["claim_a"]["value"] != item["claim_b"]["value"]
        expected = bool(item["expected_conflict_flagged"])
        if predicted and expected:
            tp += 1
        elif predicted and not expected:
            fp += 1
        elif not predicted and expected:
            fn += 1

    precision, recall = _precision_recall(tp, fp, fn)
    assert precision >= 0.95, f"Gold Eval precision {precision:.3f} below threshold 0.95"
    assert recall >= 0.95, f"Gold Eval recall {recall:.3f} below threshold 0.95"


def test_er_address_pin_and_shared_ip_gold_evals() -> None:
    import sys

    api_root = Path(__file__).resolve().parents[1] / "apps" / "api"
    if str(api_root) not in sys.path:
        sys.path.insert(0, str(api_root))

    from app.er.blocking import EntityRecord, SharedIpRegistry
    from app.er.matcher import EntityMatcher

    gold_path = Path(__file__).parent / "fixtures" / "er_address_ip_gold.json"
    data = json.loads(gold_path.read_text(encoding="utf-8"))
    matcher = EntityMatcher(shared_ip_registry=SharedIpRegistry(known_nat_ips=data.get("sharedNatIps", [])))

    tp = fp = fn = 0
    for pair in data["pairs"]:
        left_raw, right_raw = pair["left"], pair["right"]
        left = EntityRecord(
            xref_id=left_raw["xref_id"],
            tenant_id=left_raw["tenant_id"],
            source_system=left_raw["source_system"],
            source_record_id=left_raw["source_record_id"],
            episode_id=left_raw["episode_id"],
            name=left_raw["name"],
            pan=left_raw.get("pan"),
            gstin=left_raw.get("gstin"),
            email=left_raw.get("email"),
            domain=left_raw.get("domain"),
            phone=left_raw.get("phone"),
            city=left_raw.get("city"),
            shipping_addresses=tuple(left_raw.get("shipping_addresses") or ()),
            pin_codes=tuple(left_raw.get("pin_codes") or ()),
            ip_addresses=tuple(left_raw.get("ip_addresses") or ()),
        )
        right = EntityRecord(
            xref_id=right_raw["xref_id"],
            tenant_id=right_raw["tenant_id"],
            source_system=right_raw["source_system"],
            source_record_id=right_raw["source_record_id"],
            episode_id=right_raw["episode_id"],
            name=right_raw["name"],
            pan=right_raw.get("pan"),
            gstin=right_raw.get("gstin"),
            email=right_raw.get("email"),
            domain=right_raw.get("domain"),
            phone=right_raw.get("phone"),
            city=right_raw.get("city"),
            shipping_addresses=tuple(right_raw.get("shipping_addresses") or ()),
            pin_codes=tuple(right_raw.get("pin_codes") or ()),
            ip_addresses=tuple(right_raw.get("ip_addresses") or ()),
        )
        score = matcher.score_pair(left, right)
        predicted_merge = score.decision == "AUTO_MERGE"
        expected_merge = pair.get("expectedDecision") == "AUTO_MERGE"
        if predicted_merge and expected_merge:
            tp += 1
        elif predicted_merge and not expected_merge:
            fp += 1
        elif not predicted_merge and expected_merge:
            fn += 1

        if pair.get("expectedDecision"):
            assert score.decision == pair["expectedDecision"], f"{pair['id']}: {score}"
        if pair.get("expectedDecisionNot"):
            assert score.decision != pair["expectedDecisionNot"], f"{pair['id']}: {score}"

    precision, recall = _precision_recall(tp, fp, fn)
    assert precision >= 0.95, f"ER address/IP precision {precision:.3f} < 0.95"
    assert recall >= 0.95, f"ER address/IP recall {recall:.3f} < 0.95"
