"""Phase 13 pre-eval test: harder 128-pair adversarial messy ER benchmark scorecard."""
from __future__ import annotations

import json
from pathlib import Path

from evals.run_er_benchmark import REQUIRED_CATEGORIES, run_benchmark

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "hard_messy_er_benchmark.json"


def test_hard_messy_er_benchmark_fixture_coverage() -> None:
    assert FIXTURE_PATH.exists(), f"Missing benchmark fixture: {FIXTURE_PATH}"
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    pairs = data["pairs"]
    assert len(pairs) >= 120, f"Expected >= 120 pairs, got {len(pairs)}"
    categories = {p["category"] for p in pairs}
    missing = set(REQUIRED_CATEGORIES) - categories
    assert not missing, f"Missing adversarial categories: {sorted(missing)}"
    for cat in REQUIRED_CATEGORIES:
        count = sum(1 for p in pairs if p["category"] == cat)
        assert count >= 12, f"Category {cat!r} has only {count} pairs (need >= 12)"


def test_hard_messy_er_benchmark_scorecard_gates() -> None:
    report = run_benchmark(FIXTURE_PATH)
    assert report["totalPairs"] >= 120
    assert report["matchRate"] >= 0.92, f"Match Rate {report['matchRate']:.4f} < 0.92: {report}"
    assert report["falseMergeRate"] <= 0.02, f"False-Merge Rate {report['falseMergeRate']:.4f} > 0.02: {report}"
    assert report["supernodeFalseMerges"] == 0, f"Supernode false merges: {report['supernodeFalseMerges']}"
    assert report["pinOnlyFalseMerges"] == 0, f"PIN-only false merges: {report['pinOnlyFalseMerges']}"
    assert report["precision"] >= 0.95, f"Precision {report['precision']:.4f} < 0.95"
    assert report["recall"] >= 0.92, f"Recall {report['recall']:.4f} < 0.92"
    # Deterministic repeatable run
    report2 = run_benchmark(FIXTURE_PATH)
    assert report == report2
