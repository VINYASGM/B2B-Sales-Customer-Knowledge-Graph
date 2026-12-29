"""Reproducible pre-eval p50/p95 latency benchmark harness (zero external network)."""
from __future__ import annotations

import asyncio
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.er.blocking import EntityRecord, SharedIpRegistry  # noqa: E402
from app.er.matcher import EntityMatcher  # noqa: E402
from app.graph.contracts import AuthContext  # noqa: E402
from app.graph.seed import InMemoryGraphRepository  # noqa: E402
from app.workflows.account_brief import AccountBriefWorkflow, match_accounts_by_lookup  # noqa: E402
from app.workflows.territory_query import TerritoryQueryWorkflow, TerritoryStructuredFilters  # noqa: E402


def _percentile(samples_ms: list[float], p: float) -> float:
    if not samples_ms:
        return 0.0
    ordered = sorted(samples_ms)
    idx = max(0, min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1))
    return round(ordered[idx], 3)


def _measure(label: str, fn: Any, *, warmup: int = 5, iterations: int = 40) -> dict[str, Any]:
    for _ in range(warmup):
        fn()
    samples: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return {
        "operation": label,
        "iterations": iterations,
        "p50Ms": _percentile(samples, 0.50),
        "p95Ms": _percentile(samples, 0.95),
        "maxMs": round(max(samples), 3),
    }


def _load_benchmark_records() -> tuple[list[EntityRecord], list[str]]:
    path = REPO_ROOT / "evals" / "fixtures" / "hard_messy_er_benchmark.json"
    if not path.exists():
        return [], []
    data = json.loads(path.read_text(encoding="utf-8"))
    recs: list[EntityRecord] = []
    for pair in data["pairs"]:
        for side in ("left", "right"):
            raw = pair[side]
            recs.append(
                EntityRecord(
                    xref_id=str(raw["xref_id"]),
                    tenant_id=str(raw.get("tenant_id", "tenant-demo")),
                    source_system=str(raw.get("source_system", "crm")),
                    source_record_id=str(raw.get("source_record_id", raw["xref_id"])),
                    episode_id=str(raw.get("episode_id", f"ep-{raw['xref_id']}")),
                    name=str(raw["name"]),
                    pan=raw.get("pan"),
                    gstin=raw.get("gstin"),
                    cin=raw.get("cin"),
                    email=raw.get("email"),
                    domain=raw.get("domain"),
                    phone=raw.get("phone"),
                    city=raw.get("city"),
                    shipping_addresses=tuple(raw.get("shipping_addresses") or ()),
                    pin_codes=tuple(raw.get("pin_codes") or ()),
                    ip_addresses=tuple(raw.get("ip_addresses") or ()),
                    device_ids=tuple(raw.get("device_ids") or ()),
                )
            )
    return recs, list(data.get("sharedNatIps", []))


def main() -> int:
    repo = InMemoryGraphRepository()
    auth = AuthContext(
        subject_id="bench-user",
        tenant_id="tenant-demo",
        is_admin=True,
        allow_unrestricted_territories=True,
    )
    accounts = repo.list_accounts(auth)
    target = accounts[0]
    brief_wf = AccountBriefWorkflow()
    territory_wf = TerritoryQueryWorkflow()
    er_records, shared_ips = _load_benchmark_records()
    matcher = EntityMatcher(shared_ip_registry=SharedIpRegistry(known_nat_ips=shared_ips))

    results = [
        _measure(
            "account_lookup (name/gstin/domain/phone)",
            lambda: match_accounts_by_lookup(accounts, target.hierarchy.gstin),
            iterations=60,
        ),
        _measure(
            "account_brief (PPR + corroboration + next_needs)",
            lambda: asyncio.run(
                brief_wf.build_brief(account=target, auth=auth, peer_accounts=accounts)
            ),
            iterations=40,
        ),
        _measure(
            "territory_query (district/PIN + ranking)",
            lambda: asyncio.run(
                territory_wf.execute(
                    accounts=accounts,
                    query="",
                    filters=TerritoryStructuredFilters(district="Pune"),
                )
            ),
            iterations=50,
        ),
        _measure(
            f"er_matching ({len(er_records)} records, blocking+scoring)",
            lambda: matcher.match_records(er_records),
            warmup=2,
            iterations=15,
        ),
    ]

    print("ThinkGraph Pre-Eval Latency Baseline (in-process, zero network)")
    print("=" * 76)
    print(f"{'Operation':<48} {'N':>4} {'p50 ms':>8} {'p95 ms':>8} {'max ms':>8}")
    print("-" * 76)
    for r in results:
        print(
            f"{r['operation']:<48} {r['iterations']:>4} "
            f"{r['p50Ms']:>8.3f} {r['p95Ms']:>8.3f} {r['maxMs']:>8.3f}"
        )
    if "--json" in sys.argv:
        print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
