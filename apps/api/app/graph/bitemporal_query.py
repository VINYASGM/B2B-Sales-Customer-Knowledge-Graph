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


def _collect_account_milestones(account: AccountRecord) -> list[TimelineMilestone]:
    """Build combined valid-time event milestones and recorded/ingested-date markers for an account."""
    out: list[TimelineMilestone] = []
    short_name = account.name.split()[0] if account.name else account.id
    for ev in account.timeline:
        out.append(
            TimelineMilestone(
                id=f"{account.id}:{ev.id}",
                date=ev.date[:10],
                label=f"{short_name}: {ev.title}",
                category=ev.category,
                account_id=account.id,
                ingested_at=ev.ingested_at[:10] if ev.ingested_at else None,
                kind="valid",
                count=1,
            )
        )

    # Aggregate newly added / recorded data dates across provenance, nodes, claims, and records.
    recorded_counts: dict[str, int] = {}
    recorded_sources: dict[str, set[str]] = {}

    def _bump(dt: str | None, source_tag: str) -> None:
        if not dt or len(dt) < 10:
            return
        day = dt[:10]
        if not (day[0:4].isdigit() and day[4] == "-" and day[7] == "-"):
            return
        recorded_counts[day] = recorded_counts.get(day, 0) + 1
        recorded_sources.setdefault(day, set()).add(source_tag)

    for prov in (account.provenance or {}).values():
        _bump(prov.ingested_at, prov.connector or "source")
    for gn in account.graph_nodes:
        _bump(gn.ingested_at, "hierarchy")
    for cl in account.claims:
        _bump(cl.ingested_at, cl.category)
    for iv in account.invoices:
        _bump(iv.ingested_at, "invoice")
    for ctr in account.contracts:
        _bump(ctr.ingested_at, "contract")
    for dl in account.deals:
        _bump(dl.ingested_at, "deal")
    for tk in account.tickets:
        _bump(tk.ingested_at, "ticket")
    for tn in account.tenders:
        _bump(tn.ingested_at, "tender")
    for cm in account.communications:
        _bump(cm.ingested_at, "message")
    for ev in account.timeline:
        _bump(ev.ingested_at, ev.category.lower())

    for day, cnt in sorted(recorded_counts.items()):
        tags = sorted(recorded_sources.get(day, set()))[:2]
        src_hint = f" ({', '.join(tags)})" if tags else ""
        out.append(
            TimelineMilestone(
                id=f"{account.id}:rec:{day}",
                date=day,
                label=f"{short_name}: {cnt} record{'s' if cnt != 1 else ''} added{src_hint}",
                category="Stewardship",
                account_id=account.id,
                ingested_at=day,
                kind="recorded",
                count=cnt,
            )
        )
    return out


def _ensure_four_tier_hierarchy(
    acc: AccountRecord,
    raw_acc: AccountRecord,
    nodes_by_id: dict[str, GraphNodeData],
    edges_by_id: dict[str, GraphEdgeData],
    group_root_by_name: dict[str, str],
    legal_by_acc: dict[str, str],
    *,
    as_of: str | None = None,
    system_as_of: str | None = None,
) -> None:
    """Guarantee all 4 statutory tiers (Owner Group -> Legal Entity -> Tax Unit -> Site/Location) exist when absent from raw account payload."""
    # Never fabricate synthetic hierarchy nodes for accounts that have zero active nodes
    # at the requested (as_of, system_as_of) time-travel window.
    if not acc.graph_nodes:
        return

    base_prov = acc.graph_nodes[0].provenance_id
    prov = acc.provenance.get(base_prov)
    default_conf = prov.confidence if prov is not None else 0.95
    default_ep = prov.epistemic if prov is not None else EpistemicKind.OBSERVED_FACT
    default_vf = acc.graph_nodes[0].valid_from or (prov.valid_from if prov is not None else "2024-04-01")
    default_ing = acc.graph_nodes[0].ingested_at or (prov.ingested_at if prov is not None else None)

    if not is_window_active(default_vf, None, default_ing, None, as_of=as_of, system_as_of=system_as_of):
        return

    raw_tiers = {n.tier for n in raw_acc.graph_nodes}
    present_nodes = [n for n in nodes_by_id.values() if n.account_id == acc.id]

    # Tier 1: Owner / Commercial Group
    grp_name = acc.hierarchy.commercial_group
    grp_id = group_root_by_name.get(grp_name)
    if grp_id is None and HierarchyTier.COMMERCIAL_GROUP not in raw_tiers:
        grp_id = f"{acc.id}-tier-group"
        nodes_by_id[grp_id] = GraphNodeData(
            id=grp_id,
            label=grp_name,
            tier=HierarchyTier.COMMERCIAL_GROUP,
            entity_kind="company",
            hop=1,
            relationship="owner_group",
            account_id=acc.id,
            provenance_id=base_prov,
            valid_from=default_vf,
            ingested_at=default_ing,
            tenant_id=acc.tenant_id,
            territory=acc.territory,
            commercial_group=grp_name,
            confidence=default_conf,
            epistemic=default_ep,
            connector=prov.connector if prov else None,
            source_label=prov.source_label if prov else None,
        )
        group_root_by_name[grp_name] = grp_id

    # Tier 2: Legal Entity (Legal name + PAN/CIN)
    legal_id = legal_by_acc.get(acc.id) or next(
        (n.id for n in present_nodes if n.tier == HierarchyTier.LEGAL_ENTITY),
        None,
    )
    if legal_id is None and HierarchyTier.LEGAL_ENTITY not in raw_tiers:
        legal_id = f"{acc.id}-tier-legal"
        nodes_by_id[legal_id] = GraphNodeData(
            id=legal_id,
            label=acc.hierarchy.legal_entity,
            tier=HierarchyTier.LEGAL_ENTITY,
            entity_kind="company",
            statutory_id=acc.hierarchy.pan or acc.hierarchy.cin,
            hop=0,
            relationship="legal_entity",
            account_id=acc.id,
            provenance_id=base_prov,
            valid_from=default_vf,
            ingested_at=default_ing,
            tenant_id=acc.tenant_id,
            territory=acc.territory,
            commercial_group=grp_name,
            confidence=default_conf,
            epistemic=default_ep,
            connector=prov.connector if prov else None,
            source_label=prov.source_label if prov else None,
        )
        legal_by_acc[acc.id] = legal_id

    if grp_id and legal_id and grp_id != legal_id and not any(
        e.source == grp_id and e.target == legal_id for e in edges_by_id.values()
    ):
        eid = f"e-tier-owns-{acc.id}"
        edges_by_id.setdefault(
            eid,
            GraphEdgeData(
                id=eid,
                source=grp_id,
                target=legal_id,
                label="OWNS_ENTITY",
                epistemic=default_ep,
                relationship_kind="ownership",
                provenance_id=base_prov,
                confidence=default_conf,
                valid_from=default_vf,
                ingested_at=default_ing,
            ),
        )

    # Tier 3: Tax Unit (GSTIN)
    tax_id = next((n.id for n in present_nodes if n.tier == HierarchyTier.TAX_UNIT), None)
    if tax_id is None and HierarchyTier.TAX_UNIT not in raw_tiers and acc.hierarchy.gstin:
        tax_id = f"{acc.id}-tier-tax"
        nodes_by_id[tax_id] = GraphNodeData(
            id=tax_id,
            label=f"Tax Unit ({acc.hierarchy.gstin[:2]})",
            tier=HierarchyTier.TAX_UNIT,
            entity_kind="company",
            statutory_id=acc.hierarchy.gstin,
            state_code=acc.hierarchy.gstin[:2] if len(acc.hierarchy.gstin) >= 2 else None,
            hop=1,
            relationship="tax_unit",
            account_id=acc.id,
            provenance_id=base_prov,
            valid_from=default_vf,
            ingested_at=default_ing,
            tenant_id=acc.tenant_id,
            territory=acc.territory,
            commercial_group=grp_name,
            confidence=default_conf,
            epistemic=default_ep,
            connector=prov.connector if prov else None,
            source_label=prov.source_label if prov else None,
        )
        if legal_id:
            eid = f"e-tier-tax-{acc.id}"
            edges_by_id.setdefault(
                eid,
                GraphEdgeData(
                    id=eid,
                    source=legal_id,
                    target=tax_id,
                    label="REGISTERED_GSTIN",
                    epistemic=default_ep,
                    relationship_kind="tax",
                    provenance_id=base_prov,
                    confidence=default_conf,
                    valid_from=default_vf,
                    ingested_at=default_ing,
                ),
            )

    # Tier 4: Location / Site or Lab
    site_id = next((n.id for n in present_nodes if n.tier == HierarchyTier.SITE_OR_LAB), None)
    if site_id is None and HierarchyTier.SITE_OR_LAB not in raw_tiers and acc.hierarchy.site_name:
        site_id = f"{acc.id}-tier-site"
        nodes_by_id[site_id] = GraphNodeData(
            id=site_id,
            label=acc.hierarchy.site_name,
            tier=HierarchyTier.SITE_OR_LAB,
            entity_kind="company",
            state_code=acc.hierarchy.gstin[:2] if acc.hierarchy.gstin and len(acc.hierarchy.gstin) >= 2 else None,
            hop=2,
            relationship="location",
            account_id=acc.id,
            provenance_id=base_prov,
            valid_from=default_vf,
            ingested_at=default_ing,
            tenant_id=acc.tenant_id,
            territory=acc.territory,
            commercial_group=grp_name,
            confidence=default_conf,
            epistemic=default_ep,
            connector=prov.connector if prov else None,
            source_label=prov.source_label if prov else None,
        )
        parent_for_site = tax_id or legal_id
        if parent_for_site:
            eid = f"e-tier-site-{acc.id}"
            edges_by_id.setdefault(
                eid,
                GraphEdgeData(
                    id=eid,
                    source=parent_for_site,
                    target=site_id,
                    label="OPERATES_SITE",
                    epistemic=default_ep,
                    relationship_kind="location",
                    provenance_id=base_prov,
                    confidence=default_conf,
                    valid_from=default_vf,
                    ingested_at=default_ing,
                ),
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
    orders = [
        od for od in account.orders
        if _keep(od.valid_from, od.valid_until, od.ingested_at, od.invalidated_at, od.provenance_id)[0]
    ]
    web_sessions = [
        ws for ws in account.web_sessions
        if _keep(ws.valid_from, None, ws.ingested_at, ws.invalidated_at, ws.provenance_id)[0]
    ]
    external_signals = [
        es for es in account.external_signals
        if _keep(es.valid_from, es.valid_until, es.ingested_at, es.invalidated_at, es.provenance_id)[0]
    ]
    devices = [
        dv for dv in account.devices
        if as_of is None or dv.last_seen_at[:10] <= as_of[:10]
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

    milestones = _collect_account_milestones(account)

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
            "orders": orders,
            "web_sessions": web_sessions,
            "devices": devices,
            "external_signals": external_signals,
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
        milestones.extend(_collect_account_milestones(raw_acc))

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
                        "has_conflict": (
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

    raw_by_id = {ra.id: ra for ra in accounts}
    for acc in filtered_accounts:
        raw_acc = raw_by_id.get(acc.id, acc)
        _ensure_four_tier_hierarchy(
            acc,
            raw_acc,
            nodes_by_id,
            edges_by_id,
            group_root_by_name,
            legal_by_acc,
            as_of=as_of,
            system_as_of=system_as_of,
        )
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
                    active_fire=acc.active_fire.has_fire and stk.is_champion,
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
                    has_conflict=s_prov is not None and s_prov.conflict_with is not None,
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

    milestones.sort(key=lambda m: (m.date, 0 if m.kind == "valid" else 1, m.id))
    # Keep at most 1 representative milestone per (kind, date) when trimming so the entire
    # timeline range (including latest dates) always remains visible on the number line.
    if len(milestones) > 200:
        deduped: list[TimelineMilestone] = []
        seen_keys: set[tuple[str, str]] = set()
        for ms in milestones:
            key = (ms.kind, ms.date)
            if key not in seen_keys:
                seen_keys.add(key)
                deduped.append(ms)
        milestones = deduped
    return GlobalGraphResponse(
        nodes=nodes,
        edges=edges,
        milestones=milestones,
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
