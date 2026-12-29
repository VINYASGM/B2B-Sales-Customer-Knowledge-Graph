"""Phase 11 TDD: ckg.bundle.v1 Graph Bundle ingestion, per-item CSV provenance & sample downloads."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.graph.contracts import AuthContext
from app.graph.seed import InMemoryGraphRepository
from app.ingestion.customer_service import ingest_customer_content
from app.main import app

ADMIN_AUTH = AuthContext(
    subject_id="steward-1",
    tenant_id="tenant-demo",
    roles=["admin", "steward"],
    territories=[],
    scopes=["ckg:read", "ckg:steward"],
    is_admin=True,
    allow_unrestricted_territories=True,
)


def _sample_bundle_dict() -> dict[str, object]:
    return {
        "schema_version": "ckg.bundle.v1",
        "source_system": "bundle_import",
        "source_documents": [
            {
                "doc_id": "doc-b1-ledger",
                "source_system": "tally_prime",
                "title": "Apex Robotics FY25-FY26 Ledger",
                "body_text": "Apex Robotics Pvt Ltd | PAN AABCA1234K | GSTIN 27AABCA1234K1Z5 | Net 60",
                "valid_from": "2024-04-01",
                "ingested_at": "2026-12-20T08:00:00Z",
            }
        ],
        "accounts": [
            {
                "id": "apex-robotics-pune",
                "name": "Apex Robotics Pvt. Ltd.",
                "commercial_group": "Apex Automation Group",
                "industry": "Industrial Robotics",
                "region": "Pune, Maharashtra (MH-27)",
                "territory": "MH-27",
                "owner": "Rohan Deshmukh",
                "arr_inr_lakhs": 52.0,
                "pan": "AABCA1234K",
                "gstin": "27AABCA1234K1ZY",
                "cin": "U29100PN2019PTC182001",
                "site_name": "Bhosari MIDC Plant",
                "payment_terms": "Net 60",
                "conflicting_payment_terms": {"source_label": "HubSpot CRM", "value": "Net 45"},
                "hierarchy_nodes": [
                    {"id": "apx-grp", "label": "Apex Automation Group", "tier": "COMMERCIAL_GROUP", "hop": 1, "relationship": "parent_group", "excerpt": "Apex group parent filing."},
                    {"id": "apx-leg", "label": "Apex Robotics Pvt. Ltd.", "tier": "LEGAL_ENTITY", "hop": 0, "relationship": "focal", "statutory_id": "AABCA1234K", "state_code": "27", "excerpt": "Apex MCA CIN U29100PN2019PTC182001."},
                    {"id": "apx-tax", "label": "Pune MH-27 Tax Unit", "tier": "TAX_UNIT", "hop": 1, "relationship": "tax_unit", "statutory_id": "27AABCA1234K1ZY", "state_code": "27", "excerpt": "GSTN 27AABCA1234K1ZY active."},
                    {"id": "apx-site", "label": "Bhosari MIDC Plant", "tier": "SITE_OR_LAB", "hop": 2, "relationship": "site", "state_code": "27", "excerpt": "Bhosari cobot assembly site."},
                ],
                "edges": [
                    {"source": "apx-grp", "target": "apx-leg", "label": "owns", "epistemic": "OBSERVED_FACT", "valid_from": "2024-04-01"},
                    {"source": "apx-leg", "target": "apx-tax", "label": "has_tax_unit", "epistemic": "OBSERVED_FACT", "valid_from": "2024-04-01"},
                    {"source": "apx-tax", "target": "apx-site", "label": "operates", "epistemic": "OBSERVED_FACT", "valid_from": "2024-04-01"},
                ],
                "contacts": [
                    {"id": "apx-c1", "name": "Ritu Sharma", "role": "VP Ops", "department": "Operations", "email": "r.sharma@apexrobotics.in", "is_champion": True, "last_verified_at": "2026-12-10"},
                    {"id": "apx-c2", "name": "Dev Mehta", "role": "Procurement Head", "department": "Procurement", "email": "d.mehta@apexrobotics.in", "last_verified_at": "2026-12-15"},
                ],
                "invoices": [
                    {"number": "INV-APX-26", "amount_inr_lakhs": 52.0, "status": "paid", "issued_at": "2026-04-12", "due_at": "2026-06-11"},
                ],
                "contracts": [
                    {"title": "FY26 Supply MSA", "value_inr_lakhs": 52.0, "status": "active", "start_date": "2026-04-01", "end_date": "2027-03-31", "payment_terms": "Net 60"},
                ],
                "deals": [
                    {"title": "Q2 Expansion", "stage": "proposal", "amount_inr_lakhs": 28.0, "expected_close": "2027-02-28"},
                ],
                "tickets": [
                    {"ticket_ref": "ZD-9910", "severity": "P2", "status": "open", "summary": "Drive calibration drift", "opened_at": "2026-12-20"},
                ],
                "bom_items": [
                    {"part_number": "TI-LM2596", "description": "Buck regulator", "quantity": 400, "lifecycle_status": "NRND", "replacement_part": "TI-TPS54331"},
                ],
                "tenders": [
                    {"reference_id": "GEM/2026/B/999111", "portal": "GeM", "title": "Industrial Cobots", "value_inr_lakhs": 80.0, "status": "active", "published_at": "2026-12-01"},
                ],
                "communications": [
                    {"channel": "email", "direction": "inbound", "subject": "BOM Quote", "excerpt": "Need TI-TPS54331 quote.", "occurred_at": "2026-12-18T10:00:00Z"},
                ],
                "timeline": [
                    {"date": "2024-05-01", "category": "Commercial", "title": "FY24 Contract", "summary": "Initial supply.", "valid_until": "2026-03-31"},
                    {"date": "2026-04-12", "category": "Commercial", "title": "FY26 Renewal", "summary": "Renewed at 52L."},
                ],
            }
        ],
    }


def test_bundle_dry_run_zero_mutations_and_rich_counts() -> None:
    repo = InMemoryGraphRepository(seed=True)
    before = len(repo.list_accounts(ADMIN_AUTH))
    summary = ingest_customer_content(
        repo=repo,
        auth=ADMIN_AUTH,
        content=json.dumps(_sample_bundle_dict()),
        fmt="json",
        source_system="bundle_import",
        dry_run=True,
    )
    assert summary.zero_mutations is True
    assert len(repo.list_accounts(ADMIN_AUTH)) == before
    assert summary.records_accepted == 1
    assert summary.hierarchy_nodes_count == 4
    assert summary.contacts_count == 2
    assert summary.invoices_count == 1
    assert summary.contracts_count == 1
    assert summary.deals_count == 1
    assert summary.tickets_count == 1
    assert summary.edges_count == 3
    assert summary.provenance_count >= 12
    assert summary.conflicts_flagged >= 1


def test_bundle_commit_persists_unique_per_item_provenance_and_source_docs() -> None:
    repo = InMemoryGraphRepository(seed=True)
    summary = ingest_customer_content(
        repo=repo,
        auth=ADMIN_AUTH,
        content=json.dumps(_sample_bundle_dict()),
        fmt="json",
        source_system="bundle_import",
        dry_run=False,
    )
    assert summary.zero_mutations is False
    assert "apex-robotics-pune" in summary.created_account_ids
    acc = repo.get_account("apex-robotics-pune", ADMIN_AUTH)
    assert acc is not None
    # Zero shared provenance IDs across graph nodes
    node_provs = [n.provenance_id for n in acc.graph_nodes]
    assert len(node_provs) == len(set(node_provs)), f"Shared provenance in bundle nodes: {node_provs}"
    # Every edge carries valid provenance
    for e in acc.graph_edges:
        assert e.provenance_id and e.provenance_id in acc.provenance
    assert len(acc.invoices) == 1
    assert len(acc.contracts) == 1
    assert len(acc.deals) == 1
    assert len(acc.tickets) == 1
    assert len(acc.bom_items) == 1
    assert len(acc.tenders) == 1
    assert len(acc.communications) == 1
    assert len(acc.source_documents) >= 1


def test_flat_csv_import_creates_distinct_provenance_per_node() -> None:
    repo = InMemoryGraphRepository(seed=True)
    csv_text = (
        "name,pan,gstin,city,arr_inr_lakhs,contact_name,email,payment_terms\n"
        "Zenith Valves Pvt Ltd,AABCZ1234K,27AABCZ1234K1Z9,Pune,28.5,Rajesh Iyer,r.iyer@zenithvalves.in,Net 45\n"
    )
    summary = ingest_customer_content(
        repo=repo,
        auth=ADMIN_AUTH,
        content=csv_text,
        fmt="csv",
        source_system="csv_upload",
        dry_run=False,
    )
    assert summary.records_accepted == 1
    acc = repo.get_account("zenith-valves-pvt-ltd", ADMIN_AUTH)
    assert acc is not None
    node_provs = [n.provenance_id for n in acc.graph_nodes]
    assert len(node_provs) == len(set(node_provs)), f"Flat CSV reused provenance across nodes: {node_provs}"
    for e in acc.graph_edges:
        assert e.provenance_id and e.provenance_id in acc.provenance


def test_onboarding_sample_download_endpoints() -> None:
    client = TestClient(app)
    r_json = client.get("/api/onboarding/samples/bundle-json")
    assert r_json.status_code == 200
    bundle = r_json.json()
    assert bundle["schema_version"] == "ckg.bundle.v1"
    assert len(bundle["accounts"]) >= 2

    r_csv = client.get("/api/onboarding/samples/flat-csv")
    assert r_csv.status_code == 200
    assert "name" in r_csv.text.splitlines()[0]
    assert len(r_csv.text.splitlines()) >= 3
