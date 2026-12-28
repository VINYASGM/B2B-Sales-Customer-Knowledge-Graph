"""Repeatable, idempotent demo-data seeder using the live THINKGRAPH ingestion API.

Usage (from repo root):
  apps/api/.venv/Scripts/python.exe scripts/seed-demo.py
  # or inside Docker / custom URL:
  CKG_API_URL=https://localhost python scripts/seed-demo.py
"""

from __future__ import annotations

import json
import os
import sys

import httpx

DEMO_ACCOUNTS = [
    {
        "name": "Aether EV Powertrain Systems Ltd",
        "pan": "AABCA5678K",
        "gstin": "29AABCA5678K1Z6",
        "industry": "Electric Mobility & Battery Pack OEM",
        "city": "Bengaluru",
        "region": "Bengaluru, Karnataka (KA-BLR)",
        "territory": "KA-BLR",
        "owner": "Ananya Iyer",
        "arr_inr_lakhs": 62.0,
        "email": "sourcing@aetherev.in",
        "contact_name": "Karthik Subramanian",
        "contact_role": "VP Battery Systems",
        "payment_terms": "Net 30",
    },
    {
        "name": "Bajaj Precision Robotics Pvt Ltd",
        "pan": "AAACB1234F",
        "gstin": "27AAACB1234F1Z9",
        "industry": "Industrial Automation & Cobots",
        "city": "Pune",
        "region": "Pune, Maharashtra (MH-27)",
        "territory": "MH-27",
        "owner": "Rohan Deshmukh",
        "arr_inr_lakhs": 48.5,
        "email": "procurement@bajajrobotics.in",
        "contact_name": "Vikram Kulkarni",
        "contact_role": "Head of Manufacturing",
        "payment_terms": "Net 45",
    },
    {
        "name": "Indus Grid Telematics Solutions",
        "pan": "AADCI9012M",
        "gstin": "07AADCI9012M1ZE",
        "industry": "Smart Grid & Industrial IoT",
        "city": "New Delhi",
        "region": "New Delhi, NCR (DL-NCR)",
        "territory": "DL-NCR",
        "owner": "Meera Nair",
        "arr_inr_lakhs": 38.0,
        "email": "ops@indusgrid.in",
        "contact_name": "Arjun Malhotra",
        "contact_role": "Director of Grid Operations",
        "payment_terms": "Net 30",
    },
]


def main() -> int:
    base_url = os.getenv("CKG_API_URL", "https://localhost").rstrip("/")
    with httpx.Client(base_url=base_url, verify=False, timeout=20.0) as client:
        tok_resp = client.post("/api/auth/dev-token")
        if tok_resp.status_code != 200:
            print(f"Failed to obtain dev token ({tok_resp.status_code}): {tok_resp.text}", file=sys.stderr)
            return 1
        token = tok_resp.json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}

        ingest_resp = client.post(
            "/api/onboarding/ingest",
            headers=headers,
            json={
                "content": json.dumps(DEMO_ACCOUNTS),
                "format": "json",
                "sourceSystem": "demo_seed",
            },
        )
        if ingest_resp.status_code != 200:
            print(f"Seed ingestion failed ({ingest_resp.status_code}): {ingest_resp.text}", file=sys.stderr)
            return 1
        summary = ingest_resp.json()
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
