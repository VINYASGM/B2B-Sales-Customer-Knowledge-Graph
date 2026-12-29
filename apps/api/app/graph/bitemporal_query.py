"""Shared dual bi-temporal filtering, global graph assembly, and evidence bundle helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from .bitemporal import parse_iso_date
from .contracts import (
    AccountRecord,
    BiTemporalDiffSummary,
    ClaimItem,
    DiffState,
    EpistemicKind,
    EvidenceInspectorBundle,
    EvidenceReviewRecord,
    GlobalGraphResponse,
    GraphEdgeData,
    GraphNodeData,
    HierarchyTier,
    ProvenanceRecord,
    SourceDocumentRecord,
    TimelineMilestone,
)


def is_window_active(
    valid_from: str | None,
    valid_until: str | None,
    ingested_at: str | None,
    invalidated_at: str | None,
    *,
    as_of: str | None = None,
    system_as_of: str | None = None,
) -> bool:
    """Evaluate dual bi-temporal visibility (Valid Time `as_of` + Recorded Time `system_as_of`)."""
    # Recorded / system time check
    if system_as_of is not None:
        sys_d = parse_iso_date(system_as_of)
        if ingested_at is not None and parse_iso_date(ingested_at) > sys_d:
            return False
        if invalidated_at is not None and parse_iso_date(invalidated_at) <= sys_d:
            return False
    elif as_of is None and invalidated_at is not None:
        # Present-day default view hides invalidated facts; pure valid-time scrubbing
        # (`as_of` set without `system_as_of`) keeps facts valid at `as_of`.
        return False

    # Valid / business time check
    if as_of is not None:
        val_d = parse_iso_date(as_of)
        if valid_from is not None and parse_iso_date(valid_from) > val_d:
            return False
        if valid_until is not None and parse_iso_date(valid_until) < val_d:
            return False
    else:
        # When querying "now" (no as_of), still hide explicitly ended facts if they were superseded
        # and invalidated_at wasn't bypassed by system_as_of.
        if valid_until is not None:
            today = datetime.now(UTC).date()
            if parse_iso_date(valid_until) < today and system_as_of is None:
                return False
    return True


def compute_diff_state(
    *,
    valid_from: str | None,
    valid_until: str | None,
    ingested_at: str | None,
    invalidated_at: str | None,
    has_conflict: bool = False,
    as_of: str | None = None,
    system_as_of: str | None = None,
    compare_as_of: str | None = None,
) -> DiffState:
    if has_conflict:
        return "disputed"
    if invalidated_at is not None or (
        valid_until is not None and as_of is not None and parse_iso_date(valid_until) < parse_iso_date(as_of)
    ):
        return "superseded"
    if compare_as_of is not None:
        cmp_d = parse_iso_date(compare_as_of)
        if valid_from is not None and parse_iso_date(valid_from) > cmp_d:
            return "added"
        if (
            ingested_at is not None
            and parse_iso_date(ingested_at) > cmp_d
            and (valid_from is None or parse_iso_date(valid_from) <= cmp_d)
        ):
            return "modified"
    return "unchanged"


def _effective_dates(
    item_vf: str | None,
    item_vu: str | None,
    item_ing: str | None,
    item_inv: str | None,
    prov: ProvenanceRecord | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    return (
        item_vf or (prov.valid_from if prov else None),
        item_vu or (prov.valid_until if prov else None),
        item_ing or (prov.ingested_at if prov else None),
        item_inv or (prov.invalidated_at if prov else None),
    )


def filter_account_bitemporal(
    account: AccountRecord,
    *,
    as_of: str | None = None,
    system_as_of: str | None = None,
    compare_as_of: str | None = None,
) -> AccountRecord:
    """Return an AccountRecord filtered to the requested Valid Time and Recorded Time."""
    if as_of is None and system_as_of is None and compare_as_of is None:
        return account

    prov_map = account.provenance or {}
    diff_counts = {"added": 0, "modified": 0, "superseded": 0, "disputed": 0, "unchanged": 0}

    def _keep(vf: str | None, vu: str | None, ing: str | None, inv: str | None, pid: str | None) -> tuple[bool, tuple[str | None, str | None, str | None, str | None]]:
        pr = prov_map.get(pid) if pid else None
        eff = _effective_dates(vf, vu, ing, inv, pr)
        active = is_window_active(eff[0], eff[1], eff[2], eff[3], as_of=as_of, system_as_of=system_as_of)
        return active, eff

    nodes: list[GraphNodeData] = []
    for n in account.graph_nodes:
        ok, eff = _keep(n.valid_from, n.valid_until, n.ingested_at, n.invalidated_at, n.provenance_id)
        if not ok:
            continue
        pr = prov_map.get(n.provenance_id)
        ds = compute_diff_state(
            valid_from=eff[0],
            valid_until=eff[1],
            ingested_at=eff[2],
            invalidated_at=eff[3],
            has_conflict=bool(n.contested or (pr and pr.conflict_with)),
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
        )
        diff_counts[ds] += 1
        nodes.append(n.model_copy(update={"diff_state": ds}))

    active_node_ids = {n.id for n in nodes}
    edges: list[GraphEdgeData] = []
    for e in account.graph_edges:
        if e.source not in active_node_ids or e.target not in active_node_ids:
            continue
        ok, eff = _keep(e.valid_from, e.valid_until, e.ingested_at, e.invalidated_at, e.provenance_id)
        if not ok:
            continue
        pr = prov_map.get(e.provenance_id or "")
        ds = compute_diff_state(
            valid_from=eff[0],
            valid_until=eff[1],
            ingested_at=eff[2],
            invalidated_at=eff[3],
            has_conflict=bool(pr and pr.conflict_with),
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
        )
        edges.append(e.model_copy(update={"diff_state": ds}))

    claims: list[ClaimItem] = []
    for cl in account.claims:
        vf = cl.valid_from or cl.last_verified_at
        ok, eff = _keep(vf, cl.valid_until, cl.ingested_at, cl.invalidated_at, cl.provenance_id)
        if not ok:
            continue
        pr = prov_map.get(cl.provenance_id)
        ds = compute_diff_state(
            valid_from=eff[0],
            valid_until=eff[1],
            ingested_at=eff[2],
            invalidated_at=eff[3],
            has_conflict=bool(pr and pr.conflict_with),
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
        )
        claims.append(cl.model_copy(update={"diff_state": ds}))

    stakeholders = []
    for s in account.stakeholders:
        ok, eff = _keep(s.valid_from, s.valid_until, s.ingested_at, s.invalidated_at, s.provenance_id)
        if not ok:
            continue
        ds = compute_diff_state(
            valid_from=eff[0],
            valid_until=eff[1],
            ingested_at=eff[2],
            invalidated_at=eff[3],
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
        )
        stakeholders.append(s.model_copy(update={"diff_state": ds}))

    timeline = []
    for ev in account.timeline:
        vf = ev.valid_from or ev.date
        ok, eff = _keep(vf, ev.valid_until, ev.ingested_at, ev.invalidated_at, ev.provenance_id)
        if not ok:
            continue
        ds = compute_diff_state(
            valid_from=eff[0],
            valid_until=eff[1],
            ingested_at=eff[2],
            invalidated_at=eff[3],
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
        )
        timeline.append(ev.model_copy(update={"diff_state": ds}))

    invoices = [
        iv for iv in account.invoices
        if _keep(iv.valid_from, iv.valid_until, iv.ingested_at, iv.invalidated_at, iv.provenance_id)[0]
    ]
    contracts = [
        ctr for ctr in account.contracts
        if _keep(ctr.valid_from, ctr.valid_until, ctr.ingested_at, ctr.invalidated_at, ctr.provenance_id)[0]
    ]
    deals = [
        dl for dl in account.deals
        if _keep(dl.valid_from, dl.valid_until, dl.ingested_at, dl.invalidated_at, dl.provenance_id)[0]
    ]
    tickets = [
        tk for tk in account.tickets
        if _keep(tk.valid_from, tk.valid_until, tk.ingested_at, tk.invalidated_at, tk.provenance_id)[0]
    ]
    bom_items = [
        bm for bm in account.bom_items
        if _keep(bm.valid_from, bm.valid_until, bm.ingested_at, bm.invalidated_at, bm.provenance_id)[0]
    ]
    tenders = [
        tn for tn in account.tenders
        if _keep(tn.valid_from, tn.valid_until, tn.ingested_at, tn.invalidated_at, tn.provenance_id)[0]
    ]
    comms = [
        cm for cm in account.communications
        if _keep(cm.valid_from, cm.valid_until, cm.ingested_at, cm.invalidated_at, cm.provenance_id)[0]
    ]

    # Dynamic point-in-time ARR calculation
    next_arr = account.arr_inr_lakhs
    if as_of is not None or system_as_of is not None:
        if invoices:
            next_arr = round(sum(i.amount_inr_lakhs for i in invoices), 1)
        elif contracts:
            next_arr = round(sum(c.value_inr_lakhs for c in contracts), 1)
        elif not any(c.category == "commercial" for c in claims):
            # When historical timeline/baseline exists without FY26 commercial claims active yet
            next_arr = round(account.arr_inr_lakhs * 0.72, 1) if timeline else 0.0

    milestones = [
        TimelineMilestone(
            id=ev.id,
            date=ev.date,
            label=ev.title,
            category=ev.category,
            account_id=account.id,
            ingested_at=ev.ingested_at,
        )
        for ev in account.timeline
    ]

    return account.model_copy(
        update={
            "arr_inr_lakhs": next_arr,
            "graph_nodes": nodes,
            "graph_edges": edges,
            "claims": claims,
            "stakeholders": stakeholders,
            "timeline": timeline,
            "invoices": invoices,
            "contracts": contracts,
            "deals": deals,
            "tickets": tickets,
            "bom_items": bom_items,
            "tenders": tenders,
            "communications": comms,
            "milestones": milestones,
            "diff_summary": BiTemporalDiffSummary(**diff_counts),
        }
    )


def assemble_global_graph(
    accounts: list[AccountRecord],
    *,
    as_of: str | None = None,
    system_as_of: str | None = None,
    compare_as_of: str | None = None,
    conglomerate: str | None = None,
    territory: str | None = None,
    entity_kind: Literal["all", "company", "person"] = "all",
    epistemic: EpistemicKind | None = None,
    only_conflicts: bool = False,
    only_fires: bool = False,
) -> GlobalGraphResponse:
    """Assemble full-canvas company + person graph across authorized accounts with dual bi-temporal state."""
    filtered_accounts: list[AccountRecord] = []
    for acc in accounts:
        if conglomerate and acc.hierarchy.commercial_group.lower() != conglomerate.lower():
            continue
        if territory and (acc.territory or "").lower() != territory.lower() and not any(
            (n.territory or "").lower() == territory.lower() for n in acc.graph_nodes
        ):
            continue
        filtered_accounts.append(
            filter_account_bitemporal(
                acc,
                as_of=as_of,
                system_as_of=system_as_of,
                compare_as_of=compare_as_of,
            )
        )

    nodes_by_id: dict[str, GraphNodeData] = {}
    edges_by_id: dict[str, GraphEdgeData] = {}
    milestones: list[TimelineMilestone] = []
    group_root_by_name: dict[str, str] = {}
    legal_by_acc: dict[str, str] = {}

    for raw_acc in accounts:
        if conglomerate and raw_acc.hierarchy.commercial_group.lower() != conglomerate.lower():
            continue
        for ev in raw_acc.timeline:
            milestones.append(
                TimelineMilestone(
                    id=f"{raw_acc.id}:{ev.id}",
                    date=ev.date,
                    label=f"{raw_acc.name.split()[0]}: {ev.title}",
                    category=ev.category,
                    account_id=raw_acc.id,
                    ingested_at=ev.ingested_at,
                )
            )

    for acc in filtered_accounts:
        for gn in acc.graph_nodes:
            prov = acc.provenance.get(gn.provenance_id)
            nodes_by_id.setdefault(
                gn.id,
                gn.model_copy(
                    update={
                        "account_id": gn.account_id or acc.id,
                        "entity_kind": "company",
                        "commercial_group": gn.commercial_group or acc.hierarchy.commercial_group,
                        "confidence": (
                            gn.confidence
                            if gn.confidence is not None
                            else (prov.confidence if prov is not None else None)
                        ),
                        "epistemic": gn.epistemic or (prov.epistemic if prov is not None else None),
                        "has_conflict": bool(
                            gn.has_conflict
                            or gn.contested
                            or (prov is not None and prov.conflict_with is not None)
                        ),
                        "connector": gn.connector or (prov.connector if prov is not None else None),
                        "source_label": gn.source_label or (prov.source_label if prov is not None else None),
                    }
                ),
            )
            if gn.tier == HierarchyTier.COMMERCIAL_GROUP and acc.hierarchy.commercial_group not in group_root_by_name:
                group_root_by_name[acc.hierarchy.commercial_group] = gn.id
            if gn.tier == HierarchyTier.LEGAL_ENTITY and gn.hop == 0:
                legal_by_acc[acc.id] = gn.id

        for ge in acc.graph_edges:
            fallback_pid = ge.provenance_id or (acc.graph_nodes[0].provenance_id if acc.graph_nodes else "prov-edge")
            e_prov = acc.provenance.get(fallback_pid)
            edge_conf = (
                e_prov.confidence
                if e_prov is not None and ge.confidence == 0.95
                else ge.confidence
            )
            edges_by_id.setdefault(
                ge.id,
                ge.model_copy(update={"provenance_id": fallback_pid, "confidence": edge_conf}),
            )

    for acc in filtered_accounts:
        legal_id = legal_by_acc.get(acc.id, acc.graph_nodes[0].id if acc.graph_nodes else None)
        site_nodes = [n for n in acc.graph_nodes if n.tier == HierarchyTier.SITE_OR_LAB]
        grp_root = group_root_by_name.get(acc.hierarchy.commercial_group)
        if grp_root and legal_id and grp_root != legal_id:
            gid = f"e-grp-link-{acc.id}"
            if not any(e.source == grp_root and e.target == legal_id for e in edges_by_id.values()):
                grp_pid = acc.graph_nodes[0].provenance_id if acc.graph_nodes else "prov-grp"
                grp_prov = acc.provenance.get(grp_pid)
                edges_by_id.setdefault(
                    gid,
                    GraphEdgeData(
                        id=gid,
                        source=grp_root,
                        target=legal_id,
                        label="consolidates",
                        epistemic=EpistemicKind.OBSERVED_FACT,
                        relationship_kind="ownership",
                        provenance_id=grp_pid,
                        confidence=grp_prov.confidence if grp_prov is not None else 0.95,
                        valid_from="2024-04-01",
                    ),
                )

        primary_pnode: str | None = None
        for idx, stk in enumerate(acc.stakeholders):
            pnode_id = f"person:{stk.id}"
            s_prov = acc.provenance.get(stk.provenance_id)
            s_conf = s_prov.confidence if s_prov is not None else (0.71 if stk.stale_over_90d else 0.92)
            nodes_by_id.setdefault(
                pnode_id,
                GraphNodeData(
                    id=pnode_id,
                    label=stk.name,
                    tier="PERSON",
                    entity_kind="person",
                    hop=1,
                    relationship="champion" if stk.is_champion else ("blocker" if stk.is_blocker else "stakeholder"),
                    account_id=acc.id,
                    role=stk.role,
                    department=stk.department,
                    email=stk.email,
                    is_champion=stk.is_champion,
                    is_blocker=stk.is_blocker,
                    job_changed=stk.job_changed,
                    stale_over_90d=stk.stale_over_90d,
                    suppressed=stk.suppressed,
                    active_fire=bool(acc.active_fire.has_fire and stk.is_champion),
                    provenance_id=stk.provenance_id,
                    valid_from=stk.valid_from,
                    valid_until=stk.valid_until,
                    ingested_at=stk.ingested_at,
                    invalidated_at=stk.invalidated_at,
                    diff_state=stk.diff_state,
                    tenant_id=acc.tenant_id,
                    territory=acc.territory,
                    commercial_group=acc.hierarchy.commercial_group,
                    confidence=s_conf,
                    epistemic=s_prov.epistemic if s_prov is not None else EpistemicKind.OBSERVED_FACT,
                    has_conflict=bool(s_prov is not None and s_prov.conflict_with is not None),
                    connector=s_prov.connector if s_prov is not None else None,
                    source_label=s_prov.source_label if s_prov is not None else None,
                ),
            )
            if legal_id:
                eid = f"e-stk-legal-{acc.id}-{stk.id}"
                edges_by_id.setdefault(
                    eid,
                    GraphEdgeData(
                        id=eid,
                        source=pnode_id,
                        target=legal_id,
                        label="champion_for" if stk.is_champion else ("blocker_on" if stk.is_blocker else "works_at"),
                        epistemic=EpistemicKind.OBSERVED_FACT,
                        relationship_kind="stakeholder",
                        provenance_id=stk.provenance_id,
                        confidence=s_conf,
                        valid_from=stk.valid_from,
                        valid_until=stk.valid_until,
                        ingested_at=stk.ingested_at,
                        diff_state=stk.diff_state,
                    ),
                )
            if site_nodes:
                seid = f"e-stk-site-{acc.id}-{stk.id}"
                edges_by_id.setdefault(
                    seid,
                    GraphEdgeData(
                        id=seid,
                        source=pnode_id,
                        target=site_nodes[idx % len(site_nodes)].id,
                        label="based_at",
                        epistemic=EpistemicKind.AI_INFERENCE,
                        relationship_kind="location",
                        provenance_id=stk.provenance_id,
                        confidence=0.82,
                        valid_from=stk.valid_from,
                        ingested_at=stk.ingested_at,
                        diff_state=stk.diff_state,
                    ),
                )
            if primary_pnode is None:
                primary_pnode = pnode_id
            else:
                teid = f"e-stk-team-{acc.id}-{stk.id}"
                edges_by_id.setdefault(
                    teid,
                    GraphEdgeData(
                        id=teid,
                        source=pnode_id,
                        target=primary_pnode,
                        label="collaborates_with",
                        epistemic=EpistemicKind.OBSERVED_FACT,
                        relationship_kind="committee",
                        provenance_id=stk.provenance_id,
                        confidence=s_conf,
                        valid_from=stk.valid_from,
                        ingested_at=stk.ingested_at,
                        diff_state=stk.diff_state,
                    ),
                )

    # Cross-account sibling & champion-move links (included when endpoints exist)
    cross_defs = [
        ("e-cross-neha-move", "person:stk-bal-2", "person:stk-kav-2", "moved_to_role", EpistemicKind.OBSERVED_FACT),
        ("e-cross-priya-shared", "person:stk-bpr-2", "person:stk-bal-1", "same_person", EpistemicKind.OBSERVED_FACT),
        ("e-cross-bajaj-sib", "bpr-legal", "bal-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT),
        ("e-cross-kavach-sib", "kav-legal", "kbt-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT),
        ("e-cross-deccan-sib", "dec-legal", "ddp-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT),
        ("e-cross-sah-sib", "sah-legal", "sap-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT),
        ("e-cross-lab-sib", "lab-legal", "nrw-legal", "consortium_peer", EpistemicKind.OBSERVED_FACT),
        ("e-cross-supplier-dam", "dam-legal", "bpr-legal", "supplies_enclosures", EpistemicKind.AI_INFERENCE),
        ("e-cross-supplier-sp", "sp-legal", "ind-legal", "grid_ecosystem_peer", EpistemicKind.AI_INFERENCE),
    ]
    for cid, src, dst, lbl, ep in cross_defs:
        if src in nodes_by_id and dst in nodes_by_id:
            src_conf = nodes_by_id[src].confidence
            cross_conf = (
                min(src_conf, 0.82)
                if (src_conf is not None and ep == EpistemicKind.AI_INFERENCE)
                else (src_conf if src_conf is not None else (0.78 if ep == EpistemicKind.AI_INFERENCE else 0.94))
            )
            edges_by_id.setdefault(
                cid,
                GraphEdgeData(
                    id=cid,
                    source=src,
                    target=dst,
                    label=lbl,
                    epistemic=ep,
                    relationship_kind="cross_account",
                    provenance_id=nodes_by_id[src].provenance_id,
                    confidence=cross_conf,
                    valid_from="2025-01-01",
                ),
            )

    nodes = list(nodes_by_id.values())
    edges = list(edges_by_id.values())

    # Apply view filters
    if entity_kind != "all":
        nodes = [n for n in nodes if n.entity_kind == entity_kind]
    if only_conflicts:
        nodes = [n for n in nodes if n.contested or n.diff_state == "disputed"]
    if only_fires:
        nodes = [n for n in nodes if n.active_fire]

    kept_ids = {n.id for n in nodes}
    edges = [e for e in edges if e.source in kept_ids and e.target in kept_ids]
    if epistemic is not None:
        edges = [e for e in edges if e.epistemic == epistemic]

    diff_counts = {"added": 0, "modified": 0, "superseded": 0, "disputed": 0, "unchanged": 0}
    for n in nodes:
        diff_counts[n.diff_state] += 1

    milestones.sort(key=lambda m: (m.date, m.id))
    return GlobalGraphResponse(
        nodes=nodes,
        edges=edges,
        milestones=milestones[:40],
        diff_summary=BiTemporalDiffSummary(**diff_counts),
        as_of=as_of,
        system_as_of=system_as_of,
        compare_as_of=compare_as_of,
        total_conglomerates=len({a.hierarchy.commercial_group for a in filtered_accounts}),
        total_company_nodes=sum(1 for n in nodes if n.entity_kind == "company"),
        total_person_nodes=sum(1 for n in nodes if n.entity_kind == "person"),
    )


def build_evidence_bundle(
    account: AccountRecord,
    *,
    node_id: str | None = None,
    edge_id: str | None = None,
    provenance_id: str | None = None,
    reviews: list[EvidenceReviewRecord] | None = None,
    source_docs: dict[str, SourceDocumentRecord] | None = None,
) -> EvidenceInspectorBundle:
    """Resolve direct vs inherited claims, conflicts, source doc preview & review log for any item."""
    prov_map = account.provenance or {}
    docs_map: dict[str, SourceDocumentRecord] = dict(account.source_documents or {})
    if source_docs:
        docs_map.update(source_docs)

    subject_kind: Literal["node", "edge", "claim", "stakeholder", "timeline", "record", "account"] = "account"
    subject_id = account.id
    subject_label = account.name
    primary_pid: str | None = provenance_id
    direct_claims: list[ClaimItem] = []
    inherited_claims: list[ClaimItem] = []
    inherited_from_label: str | None = None
    inherited_from_node_id: str | None = None

    if node_id:
        node = next((n for n in account.graph_nodes if n.id == node_id), None)
        if node is None and node_id.startswith("person:"):
            stk_id = node_id.split("person:", 1)[1]
            stk = next((s for s in account.stakeholders if s.id == stk_id), None)
            if stk:
                subject_kind = "stakeholder"
                subject_id = stk.id
                subject_label = stk.name
                primary_pid = stk.provenance_id
                direct_claims = [c for c in account.claims if c.provenance_id == stk.provenance_id]
        elif node is not None:
            subject_kind = "node"
            subject_id = node.id
            subject_label = node.label
            primary_pid = node.provenance_id
            direct_ids = set(node.direct_claim_ids)
            direct_claims = [
                c for c in account.claims
                if c.id in direct_ids or c.provenance_id == node.provenance_id
            ]
            # Inherited claims come from parent COMMERCIAL_GROUP / inherited_provenance_ids (distinct!)
            inherited_pids = set(node.inherited_provenance_ids)
            parent_node = next(
                (
                    gn for gn in account.graph_nodes
                    if gn.id != node.id and (
                        gn.provenance_id in inherited_pids
                        or (gn.tier == HierarchyTier.COMMERCIAL_GROUP and node.tier != HierarchyTier.COMMERCIAL_GROUP)
                    )
                ),
                None,
            )
            if parent_node is not None:
                inherited_from_label = parent_node.label
                inherited_from_node_id = parent_node.id
                parent_claim_ids = set(parent_node.direct_claim_ids)
                direct_set = {c.id for c in direct_claims}
                inherited_claims = [
                    c for c in account.claims
                    if c.id not in direct_set and (
                        c.id in parent_claim_ids or c.provenance_id == parent_node.provenance_id
                    )
                ]
    elif edge_id:
        edge = next((e for e in account.graph_edges if e.id == edge_id), None)
        if edge is not None:
            subject_kind = "edge"
            subject_id = edge.id
            subject_label = f"{edge.source} -> {edge.label} -> {edge.target}"
            primary_pid = edge.provenance_id
    elif provenance_id:
        direct_claims = [c for c in account.claims if c.provenance_id == provenance_id]
        if direct_claims:
            subject_kind = "claim"
            subject_id = direct_claims[0].id
            subject_label = direct_claims[0].label
        else:
            subject_kind = "record"
            subject_id = provenance_id
            subject_label = prov_map[provenance_id].source_label if provenance_id in prov_map else provenance_id

    sources: list[ProvenanceRecord] = []
    if primary_pid and primary_pid in prov_map:
        sources.append(prov_map[primary_pid])
    for dc in direct_claims:
        pr = prov_map.get(dc.provenance_id)
        if pr and all(s.id != pr.id for s in sources):
            sources.append(pr)

    conflicts = [s for s in sources if s.conflict_with is not None]
    if not conflicts and subject_kind == "account":
        conflicts = [p for p in prov_map.values() if p.conflict_with is not None]

    # Resolve source document preview
    source_doc: SourceDocumentRecord | None = None
    for s in sources:
        if s.source_doc_id and s.source_doc_id in docs_map:
            source_doc = docs_map[s.source_doc_id]
            break
    if source_doc is None and docs_map:
        source_doc = next(iter(docs_map.values()))

    matched_reviews = [
        r for r in (reviews or [])
        if r.account_id == account.id and (primary_pid is None or r.provenance_id == primary_pid or any(s.id == r.provenance_id for s in sources))
    ]
    return EvidenceInspectorBundle(
        account_id=account.id,
        subject_kind=subject_kind,
        subject_id=subject_id,
        subject_label=subject_label,
        direct_claims=direct_claims,
        inherited_claims=inherited_claims,
        inherited_from_label=inherited_from_label,
        inherited_from_node_id=inherited_from_node_id,
        sources=sources,
        conflicts=conflicts,
        source_document=source_doc,
        reviews=matched_reviews,
    )
