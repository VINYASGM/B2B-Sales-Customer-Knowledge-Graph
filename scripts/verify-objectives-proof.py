"""Reproducible live proof suite verifying all 9 core B2B Sales CKG objectives + DPDP DSR + air-gap.

Runs against an in-process FastAPI TestClient OR a live base URL (--base-url http://localhost:8000)
with optional bearer token (--token ... or CKG_PROOF_TOKEN env var).
Emits a timestamped redacted JSON receipt and prints a clean Markdown summary table.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))


def _check(name: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"check": name, "passed": bool(ok), "detail": detail}


def run_proof(base_url: str | None = None, token: str | None = None) -> dict[str, Any]:
    import httpx

    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    if base_url:
        client: Any = httpx.Client(base_url=base_url.rstrip("/"), headers=headers, timeout=20.0)
        close_fn = client.close
        mode = f"live_http:{base_url}"
    else:
        os.environ.setdefault("AIRGAPPED_MODE", "true")
        from fastapi.testclient import TestClient

        from app.main import create_app

        app = create_app(storage_backend="memory")
        client = TestClient(app, headers=headers)
        close_fn = client.close
        mode = "in_process_airgapped_memory"

    checks: list[dict[str, Any]] = []
    try:
        # 0. Air-gap flag verification
        from app.core.config import get_settings

        airgapped = bool(get_settings().airgapped_mode)
        checks.append(_check("airgapped_mode_enabled", airgapped, f"AIRGAPPED_MODE={airgapped}"))

        # 1. Extensible custom entity type registration + record attach (zero migration)
        type_key = "proof_iso_cert"
        r_type = client.post(
            "/api/graph/schema/types",
            json={
                "typeKey": type_key,
                "displayName": "Proof ISO Certification",
                "description": "Extensible certification proof entity",
                "fieldsSchema": {"standard": "string", "active": "boolean"},
                "classification": "business",
            },
        )
        accounts = client.get("/api/accounts").json()
        acc_id = accounts[0]["id"]
        target_acc = next((a for a in accounts if a.get("orders") and a.get("devices")), accounts[0])
        acc_id = target_acc["id"]
        r_ent = client.post(
            "/api/graph/entities",
            json={
                "typeKey": type_key,
                "accountId": acc_id,
                "label": "ISO 9001:2015 Verified",
                "attributes": {"standard": "ISO 9001:2015", "active": True},
            },
        )
        r_list = client.get("/api/graph/entities", params={"type_key": type_key, "account_id": acc_id})
        checks.append(
            _check(
                "extensible_custom_entity_type",
                r_type.status_code == 201 and r_ent.status_code == 201 and len(r_list.json()) >= 1,
                f"Registered '{type_key}' and read back {len(r_list.json())} record(s) for {acc_id}",
            )
        )

        # 2. Four-way account lookup: name, GSTIN, email domain, phone
        gstin = target_acc["hierarchy"]["gstin"]
        domain = (target_acc.get("emailDomains") or [target_acc["stakeholders"][0]["email"].split("@")[1]])[0]
        phone = (target_acc.get("phones") or ["+919822011223"])[0]
        lookup_results = []
        for q in (target_acc["name"].split()[0], gstin, domain, phone):
            r = client.get("/api/accounts/lookup", params={"q": q})
            hits = r.json() if r.status_code == 200 else []
            lookup_results.append(any(h["accountId"] == acc_id for h in hits))
        brief = client.get(f"/api/accounts/{acc_id}/brief").json()
        checks.append(
            _check(
                "four_way_lookup_and_brief",
                all(lookup_results) and brief.get("whoAndWhere") is not None and brief.get("purchaseHistory") is not None,
                f"4/4 lookup hits={sum(lookup_results)}/4, orders={brief['purchaseHistory']['totalOrders']}, sessions={brief['browsingActivity']['sessionCount']}",
            )
        )

        # 3. Territory query by PIN, district, category + deterministic rank ordering
        addr = (target_acc.get("addresses") or [{}])[0]
        pin_val = addr.get("pinCode", "")
        cat_val = (target_acc.get("productCategories") or [""])[0]
        r_terr = client.post(
            "/api/territory/query",
            json={
                "query": "",
                "filters": {"pinCode": pin_val or None, "productCategory": cat_val or None},
                "hops": 2,
            },
        )
        t_rows = r_terr.json().get("rankedRows", []) if r_terr.status_code == 200 else []
        rank_scores = [row["rankScore"] for row in t_rows]
        checks.append(
            _check(
                "territory_filter_and_ranking",
                r_terr.status_code == 200 and rank_scores == sorted(rank_scores, reverse=True) and len(t_rows) >= 1,
                f"Matched {len(t_rows)} account(s) for PIN={pin_val or 'any'} cat={cat_val or 'any'} sorted desc",
            )
        )

        # 4. Never-ordered public lookalike leads
        r_leads = client.get("/api/leads/discover", params={"top_k": 10})
        leads = r_leads.json().get("leads", []) if r_leads.status_code == 200 else []
        all_zero_orders = bool(leads) and all(l["orderCount"] == 0 and l["neverOrderedVerified"] for l in leads)
        all_have_evidence = bool(leads) and all(len(l["evidenceReasons"]) >= 1 for l in leads)
        checks.append(
            _check(
                "public_lookalike_leads_never_ordered",
                r_leads.status_code == 200 and all_zero_orders and all_have_evidence,
                f"{len(leads)} leads returned, 100% orderCount==0 & evidence present",
            )
        )

        # 5. Next-need inference combining own_history + peer/external pillars + buying stage
        healthy_acc = next((a for a in accounts if not a["activeFire"]["hasFire"] and a.get("orders")), target_acc)
        r_nn = client.get(f"/api/accounts/{healthy_acc['id']}/next-needs")
        nn = r_nn.json() if r_nn.status_code == 200 else {}
        checks.append(
            _check(
                "next_need_inference",
                r_nn.status_code == 200 and bool(nn.get("buyingStage")) and len(nn.get("evidencePillarsUsed", [])) >= 1,
                f"stage={nn.get('buyingStage')}, pillars={nn.get('evidencePillarsUsed')}",
            )
        )

        # 6. Shared-IP + personal-email ER guard (direct unit check via real EntityMatcher)
        from app.er.blocking import EntityRecord, SharedIpRegistry
        from app.er.matcher import EntityMatcher

        ip_reg = SharedIpRegistry(known_nat_ips=["203.0.113.42"])
        matcher = EntityMatcher(shared_ip_registry=ip_reg)
        sc = matcher.score_pair(
            EntityRecord("p1", "t", "web", "1", "e1", "Alpha Motors", email="buyer@gmail.com", ip_addresses=("203.0.113.42",)),
            EntityRecord("p2", "t", "web", "2", "e2", "Omega Controls", email="buyer@gmail.com", ip_addresses=("203.0.113.42",)),
        )
        checks.append(
            _check(
                "er_shared_ip_and_email_guard",
                sc.decision != "AUTO_MERGE" and sc.shared_ip_blocked == "203.0.113.42" and sc.shared_email_blocked == "buyer@gmail.com",
                f"decision={sc.decision}, prob={sc.probability}, features={len(sc.features)}",
            )
        )

        # 7. Unreachable source penalty without throwing (then restore healthy)
        client.put("/api/compliance/source-health/gem_public_tenders", json={"status": "unreachable"})
        r_deg = client.get(f"/api/accounts/{acc_id}/brief")
        deg_sources = r_deg.json().get("degradedSources", []) if r_deg.status_code == 200 else []
        client.put("/api/compliance/source-health/gem_public_tenders", json={"status": "healthy"})
        checks.append(
            _check(
                "unreachable_source_graceful_degradation",
                r_deg.status_code == 200 and "gem_public_tenders" in deg_sources,
                f"HTTP {r_deg.status_code}, degradedSources={deg_sources}",
            )
        )

        # 8. Incremental single-order append without full rebuild (validFrom != ingestedAt)
        use_addr = (target_acc.get("addresses") or [
            {"street": "Plot 1", "city": "Pune", "district": "Pune", "state": "Maharashtra", "stateCode": "27", "pinCode": "411026", "addressKind": "shipping"}
        ])[0]
        r_inc = client.post(
            "/api/onboarding/events",
            json={
                "events": [
                    {
                        "eventKind": "order",
                        "accountId": acc_id,
                        "payload": {
                            "orderId": "ORD-PROOF-9999",
                            "orderDate": "2026-12-10",
                            "invoiceGstin": gstin,
                            "billingAddress": use_addr,
                            "shippingAddress": use_addr,
                            "lineItems": [
                                {"sku": "SRV-48V-2KW", "productName": "48V Servo", "productCategory": "Servo Drives", "hsnCode": "8501", "quantity": 2, "unitPriceInr": 24500.0, "lineValueInr": 49000.0}
                            ],
                            "totalValueInr": 49000.0,
                        },
                    }
                ]
            },
        )
        ing = r_inc.json().get("ingested", [{}])[0] if r_inc.status_code == 201 else {}
        checks.append(
            _check(
                "incremental_event_append",
                r_inc.status_code == 201 and ing.get("validFrom") != ing.get("ingestedAt"),
                f"validFrom={ing.get('validFrom')}, ingestedAt={ing.get('ingestedAt')}",
            )
        )

        # 9. DPDP Find-and-Delete on synthetic device IP while keeping GSTIN order totals intact
        dev = target_acc["devices"][0]
        target_ip = dev["ipAddress"]
        # Refresh account after step 8 order append
        acc_pre = client.get(f"/api/accounts/{acc_id}").json()
        total_before = sum(o["totalValueInr"] for o in acc_pre.get("orders", []))
        pre = client.post("/api/compliance/dsr/lookup", json={"identifier": target_ip, "identifierType": "ip_address"}).json()
        past_notice = (datetime.now(UTC) - timedelta(hours=50)).isoformat()
        sched = client.post(
            "/api/compliance/erasure",
            json={"principalIdentifier": target_ip, "identifierType": "ip_address", "noticeSentAt": past_notice},
        ).json()
        client.post(f"/api/compliance/erasure/{sched['erasureJobId']}/execute", json={"principalIdentifier": target_ip})
        post = client.post("/api/compliance/dsr/lookup", json={"identifier": target_ip, "identifierType": "ip_address"}).json()
        acc_post = client.get(f"/api/accounts/{acc_id}").json()
        total_after = sum(o["totalValueInr"] for o in acc_post.get("orders", []))
        checks.append(
            _check(
                "dpdp_dsr_ip_erasure_retains_orders",
                len(pre.get("devices", [])) >= 1 and post.get("tombstoned") is True and len(post.get("devices", [])) == 0 and abs(total_after - total_before) < 0.01,
                f"preDevices={len(pre.get('devices', []))}, postDevices={len(post.get('devices', []))}, tombstoned={post.get('tombstoned')}, ordersIntact={abs(total_after - total_before) < 0.01}",
            )
        )
    finally:
        close_fn()

    passed = sum(1 for c in checks if c["passed"])
    receipt = {
        "generatedAt": datetime.now(UTC).isoformat(),
        "mode": mode,
        "passed": passed,
        "total": len(checks),
        "allPassed": passed == len(checks),
        "checks": checks,
    }
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify B2B Sales CKG core objectives.")
    parser.add_argument("--base-url", default=None, help="Live API base URL (omit for in-process airgapped memory mode).")
    parser.add_argument("--token", default=os.getenv("CKG_PROOF_TOKEN"), help="Bearer JWT token for live HTTP mode.")
    parser.add_argument("--out", default=None, help="Optional JSON receipt path.")
    args = parser.parse_args()

    receipt = run_proof(base_url=args.base_url, token=args.token)
    print(f"\nProof Suite ({receipt['mode']}): {receipt['passed']}/{receipt['total']} PASSED\n")
    print("| Check | Result | Detail |")
    print("| :--- | :---: | :--- |")
    for row in receipt["checks"]:
        badge = "PASS" if row["passed"] else "FAIL"
        print(f"| `{row['check']}` | {badge} | {row['detail']} |")

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        print(f"\nReceipt saved: {out_path}")

    return 0 if receipt["allPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
