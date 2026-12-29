"""Phase 11 TDD: Seed showcase integrity, unique per-item provenance & relational UUID tests."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SEED_PATH = ROOT / "scripts" / "seed-showcase.py"


def _load_seed_mod():
    spec = importlib.util.spec_from_file_location("seed_showcase", SEED_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_six_conglomerates_scale_and_unique_per_node_provenance() -> None:
    mod = _load_seed_mod()
    accounts = mod.build_accounts()

    conglomerates = {a.hierarchy.commercial_group for a in accounts}
    assert len(conglomerates) >= 6, f"Expected >=6 conglomerates, got {len(conglomerates)}: {conglomerates}"

    # Per-account company mini-graph stays <= 25 nodes (ADR-0015 / ADR-0008 split)
    unique_company_nodes: set[str] = set()
    unique_people_nodes: set[str] = set()
    unique_edges: set[str] = set()
    unique_prov: dict[str, object] = {}

    for acc in accounts:
        assert len(acc.graph_nodes) <= 25, f"{acc.id} exceeds 25 mini-graph nodes ({len(acc.graph_nodes)})"

        # ZERO shared provenance_id across distinct graph_nodes within the same account
        node_provs = [n.provenance_id for n in acc.graph_nodes]
        assert len(node_provs) == len(set(node_provs)), (
            f"Account {acc.id} reuses provenance_id across distinct graph nodes: {node_provs}"
        )

        # Every edge carries a valid provenance_id in account.provenance
        for edge in acc.graph_edges:
            assert edge.provenance_id, f"Edge {edge.id} in {acc.id} missing provenance_id"
            assert edge.provenance_id in acc.provenance, (
                f"Edge {edge.id} provenance {edge.provenance_id} missing from {acc.id}.provenance"
            )
            unique_edges.add(edge.id)

        for node in acc.graph_nodes:
            assert node.provenance_id in acc.provenance, f"Node {node.id} provenance missing"
            unique_company_nodes.add(node.id)

        for person in acc.stakeholders:
            assert person.provenance_id in acc.provenance, f"Stakeholder {person.id} provenance missing"
            unique_people_nodes.add(person.id)
            unique_edges.add(f"e-person-{acc.id}-{person.id}")

        for pid, prec in acc.provenance.items():
            unique_prov[pid] = prec

        # Rich 24-36 month timeline history per account
        assert len(acc.timeline) >= 4, f"Account {acc.id} has only {len(acc.timeline)} timeline events (<4)"
        dates = sorted(e.date for e in acc.timeline)
        assert dates[0] <= "2024-06-30", f"Account {acc.id} history starts too late: {dates[0]}"
        assert dates[-1] >= "2026-12-01", f"Account {acc.id} history ends too early: {dates[-1]}"

        # Rich commercial records populated
        assert len(acc.invoices) >= 1, f"{acc.id} missing invoices"
        assert len(acc.contracts) >= 1, f"{acc.id} missing contracts"
        assert len(acc.communications) >= 1, f"{acc.id} missing communications"

    # Global graph scale target: 100-160 unique nodes (company + people), 250-420 edges, >=180 provenance
    # Also include cross-account/inter-entity person edges built by global graph assembler
    total_nodes = len(unique_company_nodes) + len(unique_people_nodes)
    assert 100 <= total_nodes <= 160, f"Expected 100-160 unique nodes, got {total_nodes}"
    assert len(unique_prov) >= 180, f"Expected >=180 distinct ProvenanceRecord entries, got {len(unique_prov)}"

    # Check Sahyadri specifically: Defence Group vs Ambad Nashik Foundry have DISTINCT hashes & excerpts
    sahyadri = next(a for a in accounts if a.id == "sahyadri-aerospace-foundry")
    grp_node = next(n for n in sahyadri.graph_nodes if n.id == "sah-grp")
    site1_node = next(n for n in sahyadri.graph_nodes if n.id == "sah-site-1")
    grp_prov = sahyadri.provenance[grp_node.provenance_id]
    site1_prov = sahyadri.provenance[site1_node.provenance_id]
    assert grp_prov.id != site1_prov.id
    assert grp_prov.sha256_prefix != site1_prov.sha256_prefix
    assert grp_prov.excerpt != site1_prov.excerpt

    # Preserved scenarios check
    has_fire = any(a.active_fire.has_fire and a.active_fire.ticket_id == "ZENDESK-8841" for a in accounts)
    has_contested = any(a.contested_cluster.is_contested for a in accounts)
    has_legacy_26 = any(n.state_code == "26" for a in accounts for n in a.graph_nodes)
    has_suppressed = any(s.suppressed for a in accounts for s in a.stakeholders)
    has_minor = any(s.is_minor_or_b2c_student for a in accounts for s in a.stakeholders)
    has_superseded = any(
        p.valid_until is not None or p.invalidated_at is not None
        for a in accounts
        for p in a.provenance.values()
    )
    has_retroactive = any(
        p.valid_from < p.ingested_at[:10]
        for a in accounts
        for p in a.provenance.values()
        if p.invalidated_at is not None or p.valid_until is not None
    )
    assert has_fire and has_contested and has_legacy_26 and has_suppressed and has_minor
    assert has_superseded and has_retroactive


def test_seed_edge_count_and_relational_node_uuid_map() -> None:
    mod = _load_seed_mod()
    accounts = mod.build_accounts()

    assert hasattr(mod, "build_relational_node_uuid_map"), "Missing build_relational_node_uuid_map helper"
    node_uuid_map = mod.build_relational_node_uuid_map(accounts)

    all_edge_ids: set[str] = set()
    for acc in accounts:
        for node in acc.graph_nodes:
            assert node.id in node_uuid_map, f"Node {node.id} missing from relational UUID map"
        for person in acc.stakeholders:
            person_key = f"person:{person.id}"
            assert person_key in node_uuid_map, f"Person {person_key} missing from relational UUID map"
        for edge in acc.graph_edges:
            assert edge.source in node_uuid_map, f"Edge {edge.id} src {edge.source} not mapped to real UUID"
            assert edge.target in node_uuid_map, f"Edge {edge.id} dst {edge.target} not mapped to real UUID"
            all_edge_ids.add(edge.id)

    # Check total relational + person + cross-entity edges hit 250-420 band
    assert hasattr(mod, "build_global_graph_edges"), "Missing build_global_graph_edges helper"
    global_edges = mod.build_global_graph_edges(accounts)
    assert 250 <= len(global_edges) <= 420, f"Expected 250-420 total edges, got {len(global_edges)}"

    # Confirm source_documents generated for provenance records
    assert hasattr(mod, "build_source_documents"), "Missing build_source_documents helper"
    docs = mod.build_source_documents(accounts)
    assert len(docs) >= 24, f"Expected >=24 rich source documents, got {len(docs)}"
