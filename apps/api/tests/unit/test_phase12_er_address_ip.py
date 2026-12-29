"""Phase 12 tests: ER v2 addresses, Indian PINs, shared NAT IPs, and Gold ER pairs."""
from __future__ import annotations

import json
from pathlib import Path

from app.er.blocking import EntityRecord, SharedIpRegistry
from app.er.matcher import EntityMatcher
from app.er.normalizer import normalize_address, normalize_indian_pin, normalize_ip

ROOT = Path(__file__).resolve().parents[4]
GOLD_PATH = ROOT / "evals" / "fixtures" / "er_address_ip_gold.json"


def _to_entity(raw: dict[str, object]) -> EntityRecord:
    return EntityRecord(
        xref_id=str(raw["xref_id"]),
        tenant_id=str(raw["tenant_id"]),
        source_system=str(raw["source_system"]),
        source_record_id=str(raw["source_record_id"]),
        episode_id=str(raw["episode_id"]),
        name=str(raw["name"]),
        pan=str(raw["pan"]) if raw.get("pan") else None,
        gstin=str(raw["gstin"]) if raw.get("gstin") else None,
        email=str(raw["email"]) if raw.get("email") else None,
        domain=str(raw["domain"]) if raw.get("domain") else None,
        phone=str(raw["phone"]) if raw.get("phone") else None,
        city=str(raw["city"]) if raw.get("city") else None,
        shipping_addresses=tuple(raw.get("shipping_addresses") or ()),  # type: ignore[arg-type]
        pin_codes=tuple(raw.get("pin_codes") or ()),  # type: ignore[arg-type]
        ip_addresses=tuple(raw.get("ip_addresses") or ()),  # type: ignore[arg-type]
        device_ids=tuple(raw.get("device_ids") or ()),  # type: ignore[arg-type]
    )


def test_address_pin_and_ip_normalizers() -> None:
    assert normalize_indian_pin("560 058") == "560058"
    assert normalize_indian_pin("012345") is None
    a1 = normalize_address("Plot 16, Peenya Industrial Area Phase 3", "Bengaluru", "560058")
    a2 = normalize_address("Peenya Ind Area Ph 3, No. 16", "Bengaluru", "560058")
    assert a1 == a2
    assert normalize_ip("::ffff:203.0.113.42") == "203.0.113.42"
    assert normalize_ip("not-an-ip") is None


def test_er_gold_address_pin_and_shared_nat_ip_pairs() -> None:
    data = json.loads(GOLD_PATH.read_text(encoding="utf-8"))
    ip_reg = SharedIpRegistry(known_nat_ips=data.get("sharedNatIps", []))
    matcher = EntityMatcher(shared_ip_registry=ip_reg)

    for pair in data["pairs"]:
        left = _to_entity(pair["left"])
        right = _to_entity(pair["right"])
        score = matcher.score_pair(left, right)

        # Every score exposes full breakdown
        assert 0.0 <= score.probability <= 1.0
        assert score.decision in {"AUTO_MERGE", "POSSIBLE_MATCH", "NO_MATCH"}
        assert isinstance(score.features, tuple)

        if "expectedDecision" in pair:
            assert score.decision == pair["expectedDecision"], f"{pair['id']}: {score}"
        if "expectedDecisionNot" in pair:
            assert score.decision != pair["expectedDecisionNot"], f"{pair['id']}: {score}"
        if pair.get("expectSharedIpBlocked"):
            ip_feat = next((f for f in score.features if f.field_name == "ip_address"), None)
            assert ip_feat is not None
            assert ip_feat.status == "blocked"
            assert ip_feat.log_odds_weight == 0.0
            assert score.shared_ip_blocked == "203.0.113.42"


def test_shared_ip_registry_auto_detects_three_distinct_orgs() -> None:
    recs = [
        EntityRecord("1", "t", "web", "1", "e1", "Alpha Tech", ip_addresses=("203.0.113.99",)),
        EntityRecord("2", "t", "web", "2", "e2", "Beta Motors", ip_addresses=("203.0.113.99",)),
        EntityRecord("3", "t", "web", "3", "e3", "Gamma Energy", ip_addresses=("203.0.113.99",)),
    ]
    reg = SharedIpRegistry.from_records(recs)
    shared, reason = reg.is_shared_ip("203.0.113.99")
    assert shared is True
    assert reason and "3_distinct_orgs" in reason
    matcher = EntityMatcher(shared_ip_registry=reg)
    score = matcher.score_pair(recs[0], recs[1])
    assert score.decision != "AUTO_MERGE"
    assert score.shared_ip_blocked == "203.0.113.99"


def test_pin_only_match_never_auto_merges_alone() -> None:
    left = EntityRecord("a", "t", "web", "1", "e1", "Peenya Motors", city="Bengaluru", pin_codes=("560058",))
    right = EntityRecord("b", "t", "web", "2", "e2", "Peenya Electronics", city="Bengaluru", pin_codes=("560058",))
    score = EntityMatcher().score_pair(left, right)
    assert score.decision != "AUTO_MERGE"
    assert any(f.field_name == "pin_code" and f.status == "partial" for f in score.features)
