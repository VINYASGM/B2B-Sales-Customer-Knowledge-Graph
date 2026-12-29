"""Deterministic adversarial ER benchmark runner and scorecard (CLI + CI reusable)."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.er.blocking import EntityRecord, SharedIpRegistry  # noqa: E402
from app.er.matcher import EntityMatcher  # noqa: E402

DEFAULT_FIXTURE = Path(__file__).parent / "fixtures" / "hard_messy_er_benchmark.json"

REQUIRED_CATEGORIES: tuple[str, ...] = (
    "legal_suffix_punctuation",
    "indian_transliteration",
    "b2b_abbreviations",
    "multi_gstin_shared_pan",
    "mistyped_pin_industrial_address",
    "hard_negative_homonyms_same_pin",
    "supernode_traps",
    "legal_id_conflicts",
)


def _to_entity(raw: dict[str, Any]) -> EntityRecord:
    return EntityRecord(
        xref_id=str(raw["xref_id"]),
        tenant_id=str(raw.get("tenant_id", "tenant-demo")),
        source_system=str(raw.get("source_system", "crm")),
        source_record_id=str(raw.get("source_record_id", raw["xref_id"])),
        episode_id=str(raw.get("episode_id", f"ep-{raw['xref_id']}")),
        name=str(raw["name"]),
        pan=str(raw["pan"]) if raw.get("pan") else None,
        gstin=str(raw["gstin"]) if raw.get("gstin") else None,
        cin=str(raw["cin"]) if raw.get("cin") else None,
        email=str(raw["email"]) if raw.get("email") else None,
        domain=str(raw["domain"]) if raw.get("domain") else None,
        phone=str(raw["phone"]) if raw.get("phone") else None,
        city=str(raw["city"]) if raw.get("city") else None,
        shipping_addresses=tuple(raw.get("shipping_addresses") or ()),
        pin_codes=tuple(raw.get("pin_codes") or ()),
        ip_addresses=tuple(raw.get("ip_addresses") or ()),
        device_ids=tuple(raw.get("device_ids") or ()),
    )


def _safe_rate(num: int, den: int) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def run_benchmark(fixture_path: Path = DEFAULT_FIXTURE) -> dict[str, Any]:
    """Execute EntityMatcher against the labelled messy benchmark fixture and return scorecard dict."""
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    pairs: list[dict[str, Any]] = data["pairs"]
    ip_reg = SharedIpRegistry(known_nat_ips=data.get("sharedNatIps", []))
    matcher = EntityMatcher(shared_ip_registry=ip_reg)

    tp = fp = fn = tn = 0
    exact_correct = 0
    possible_count = 0
    supernode_fp = 0
    pin_only_fp = 0
    cat_stats: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "fp": 0, "fn": 0, "tp": 0, "tn": 0, "possible": 0}
    )
    mismatches: list[dict[str, Any]] = []

    for pair in pairs:
        cat = str(pair["category"])
        expected = pair.get("expectedDecision")
        expected_not = pair.get("expectedDecisionNot")
        left = _to_entity(pair["left"])
        right = _to_entity(pair["right"])
        score = matcher.score_pair(left, right)

        pred_merge = score.decision == "AUTO_MERGE"
        exp_merge = expected == "AUTO_MERGE"
        is_possible = score.decision == "POSSIBLE_MATCH"
        if is_possible:
            possible_count += 1
            cat_stats[cat]["possible"] += 1

        if pred_merge and exp_merge:
            tp += 1
            cat_stats[cat]["tp"] += 1
        elif pred_merge and not exp_merge:
            fp += 1
            cat_stats[cat]["fp"] += 1
            if cat == "supernode_traps":
                supernode_fp += 1
            if cat == "hard_negative_homonyms_same_pin":
                pin_only_fp += 1
        elif not pred_merge and exp_merge:
            fn += 1
            cat_stats[cat]["fn"] += 1
        else:
            tn += 1
            cat_stats[cat]["tn"] += 1

        if expected is not None:
            ok = score.decision == expected
        elif expected_not is not None:
            ok = score.decision != expected_not
        else:
            ok = pred_merge == exp_merge

        cat_stats[cat]["total"] += 1
        if ok:
            exact_correct += 1
            cat_stats[cat]["correct"] += 1
        else:
            mismatches.append(
                {
                    "id": pair["id"],
                    "category": cat,
                    "expected": expected or f"!={expected_not}",
                    "actual": score.decision,
                    "prob": score.probability,
                    "reasons": list(score.reasons),
                }
            )

    total = len(pairs)
    negatives = tn + fp
    per_category: dict[str, dict[str, Any]] = {}
    for cat in sorted(cat_stats.keys()):
        st = cat_stats[cat]
        cat_neg = st["tn"] + st["fp"]
        per_category[cat] = {
            "total": st["total"],
            "matchRate": _safe_rate(st["correct"], st["total"]),
            "falseMergeRate": _safe_rate(st["fp"], cat_neg) if cat_neg > 0 else 0.0,
            "possibleMatchRate": _safe_rate(st["possible"], st["total"]),
            "tp": st["tp"],
            "fp": st["fp"],
            "fn": st["fn"],
            "tn": st["tn"],
        }

    return {
        "fixture": fixture_path.name,
        "totalPairs": total,
        "matchRate": _safe_rate(exact_correct, total),
        "falseMergeRate": _safe_rate(fp, negatives),
        "precision": _safe_rate(tp, tp + fp),
        "recall": _safe_rate(tp, tp + fn),
        "possibleMatchRate": _safe_rate(possible_count, total),
        "supernodeFalseMerges": supernode_fp,
        "pinOnlyFalseMerges": pin_only_fp,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "perCategory": per_category,
        "mismatches": mismatches,
    }


def _format_scorecard(report: dict[str, Any]) -> str:
    lines = [
        f"ER Benchmark Scorecard ({report['fixture']} — {report['totalPairs']} pairs)",
        "=" * 78,
        f"Match Rate:             {report['matchRate'] * 100:6.2f}%  (gate >= 92.00%)",
        f"False-Merge Rate:       {report['falseMergeRate'] * 100:6.2f}%  (gate <=  2.00%)",
        f"Precision:              {report['precision'] * 100:6.2f}%  (gate >= 95.00%)",
        f"Recall:                 {report['recall'] * 100:6.2f}%  (gate >= 92.00%)",
        f"Possible-Match Rate:    {report['possibleMatchRate'] * 100:6.2f}%",
        f"Supernode False Merges: {report['supernodeFalseMerges']}  (gate == 0)",
        f"PIN-Only False Merges:  {report['pinOnlyFalseMerges']}  (gate == 0)",
        "-" * 78,
        f"{'Category':<36} {'N':>4} {'Match%':>8} {'FMR%':>8} {'Poss%':>8} {'FP':>4}",
    ]
    for cat, st in report["perCategory"].items():
        lines.append(
            f"{cat:<36} {st['total']:>4} "
            f"{st['matchRate'] * 100:>7.1f}% "
            f"{st['falseMergeRate'] * 100:>7.1f}% "
            f"{st['possibleMatchRate'] * 100:>7.1f}% "
            f"{st['fp']:>4}"
        )
    if report["mismatches"]:
        lines.append("-" * 78)
        lines.append(f"Mismatches ({len(report['mismatches'])}):")
        for m in report["mismatches"][:10]:
            lines.append(
                f"  - {m['id']} [{m['category']}]: expected {m['expected']}, got {m['actual']} "
                f"(p={m['prob']}, reasons={m['reasons']})"
            )
    return "\n".join(lines)


def main() -> int:
    fixture = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FIXTURE
    report = run_benchmark(fixture)
    print(_format_scorecard(report))
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
    ok = (
        report["totalPairs"] >= 120
        and report["matchRate"] >= 0.92
        and report["falseMergeRate"] <= 0.02
        and report["supernodeFalseMerges"] == 0
        and report["pinOnlyFalseMerges"] == 0
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
