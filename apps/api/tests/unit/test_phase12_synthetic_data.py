"""Phase 12 tests: deterministic synthetic B2B commerce, session, device, signal & prospect data."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from app.er.normalizer import validate_gstin

ROOT = Path(__file__).resolve().parents[4]
BUNDLE_PATH = ROOT / "scripts" / "synthetic_b2b_bundle.json"
SAMPLE_PATH = ROOT / "apps" / "api" / "app" / "ingestion" / "samples" / "synthetic_b2b_bundle.json"


def test_synthetic_bundle_counts_and_field_completeness() -> None:
    assert BUNDLE_PATH.exists()
    assert SAMPLE_PATH.exists()
    assert BUNDLE_PATH.read_text(encoding="utf-8") == SAMPLE_PATH.read_text(encoding="utf-8")

    bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
    accounts = bundle["accounts"]
    prospects = bundle["prospects"]
    assert len(accounts) == 20
    assert len(prospects) == 10

    total_orders = 0
    total_sessions = 0
    total_devices = 0
    total_signals = 0
    existing_pans = set()
    existing_gstins = set()
    ip_orgs: dict[str, set[str]] = {}

    for acc in accounts:
        existing_pans.add(acc["hierarchy"]["pan"])
        existing_gstins.add(acc["hierarchy"]["gstin"])
        assert validate_gstin(acc["hierarchy"]["gstin"], verify_checksum=True).is_valid
        for ord_rec in acc["orders"]:
            total_orders += 1
            assert ord_rec["orderId"]
            assert ord_rec["invoiceGstin"]
            assert len(ord_rec["billingAddress"]["pinCode"]) == 6
            assert len(ord_rec["shippingAddress"]["pinCode"]) == 6
            assert len(ord_rec["lineItems"]) >= 1
            for li in ord_rec["lineItems"]:
                assert li["sku"] and li["hsnCode"] and li["quantity"] >= 1
        for sess in acc["webSessions"]:
            total_sessions += 1
            assert sess["accountId"] or sess["anonymousId"]
            assert sess["pagesViewed"] and sess["categoriesViewed"]
            assert sess["timeOnSiteSec"] > 0
            assert sess["purposeMeta"]["lawfulBasis"]
        for dev in acc["devices"]:
            total_devices += 1
            assert dev["deviceId"] and dev["ipAddress"]
            assert dev["deviceType"] in {"mobile", "desktop", "tablet"}
            assert dev["platform"] in {"mobile", "desktop"}
            assert dev["userAgent"]
            ip_orgs.setdefault(dev["ipAddress"], set()).add(acc["id"])
        total_signals += len(acc["externalSignals"])

    assert total_orders == 120
    assert total_sessions == 200
    assert total_devices == 60
    assert total_signals >= 25
    assert any(len(orgs) >= 3 for orgs in ip_orgs.values()), "Must include shared NAT IP across >=3 companies"

    for p in prospects:
        assert p["orderCount"] == 0
        assert p["pan"] not in existing_pans
        assert p["gstin"] not in existing_gstins
        assert len(p["externalSignals"]) >= 1


def test_synthetic_generator_is_deterministic() -> None:
    before = BUNDLE_PATH.read_text(encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_synthetic_b2b_data.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.returncode == 0
    after = BUNDLE_PATH.read_text(encoding="utf-8")
    assert before == after
