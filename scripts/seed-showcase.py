"""Comprehensive, idempotent Indian B2B showcase dataset seeder for ThinkGraph CKG.

Covers 6 deep multi-tier conglomerates (14 accounts), ~125-145 unique graph nodes
(4-tier company hierarchy + People/Buying Committee), ~280-340 edges, 300+ distinct
per-item ProvenanceRecords, 30+ source documents, 24-36 months of bi-temporal history,
commercial records (invoices, contracts, deals, tickets, BOMs, tenders, communications),
and canonical relational UUID alignment across Postgres 17 tables.

Usage (against live Docker stack):
  Get-Content -Raw scripts/seed-showcase.py | docker exec -i ckg-api /app/.venv/bin/python -
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
from app.compliance.suppression import hash_identifier
from app.core.config import get_settings
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    BomItemRecord,
    CheckCoverageState,
    ClaimItem,
    CommunicationRecord,
    ContestedClusterInfo,
    ContractRecord,
    CoverageCheck,
    DealRecord,
    DraftOutreach,
    EpistemicKind,
    FlaggedIssue,
    GraphEdgeData,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    InvoiceRecord,
    PossibleMatchCase,
    PossibleMatchSide,
    ProvenanceConflict,
    ProvenanceRecord,
    SignalItem,
    SourceDocumentRecord,
    Stakeholder,
    SupportTicketRecord,
    TenderRecord,
    TimelineEvent,
)
from app.graph.postgres_repo import PostgresGraphRepository
from app.ingestion.writeback import WriteBackFieldDiff, WriteBackPlan
from app.workflows.collaboration import AccountNote, BriefSnapshot
from app.workflows.decision_logs import DecisionLogEntry

TENANT_ID = os.getenv("SHOWCASE_TENANT_ID", "tenant-default").strip()
NS = uuid.NAMESPACE_URL


def u(key: str) -> str:
    return str(uuid.uuid5(NS, f"ckg-showcase:{TENANT_ID}:{key}"))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _mk_prov(
    pid: str,
    connector: str,
    label: str,
    excerpt: str,
    *,
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT,
    valid_from: str = "2026-04-01",
    valid_until: str | None = None,
    ingested_at: str = "2026-12-26T08:00:00Z",
    invalidated_at: str | None = None,
    confidence: float = 0.96,
    source_url: str | None = None,
    conflict_with: ProvenanceConflict | None = None,
    source_doc_id: str | None = None,
) -> ProvenanceRecord:
    return ProvenanceRecord(
        id=pid,
        epistemic=epistemic,
        connector=connector,
        source_label=label,
        source_url=source_url,
        sha256_prefix=sha(f"{pid}|{connector}|{label}|{excerpt}|{valid_from}|{ingested_at}")[:8],
        valid_from=valid_from,
        valid_until=valid_until,
        ingested_at=ingested_at,
        invalidated_at=invalidated_at,
        excerpt=excerpt,
        confidence=confidence,
        conflict_with=conflict_with,
        source_doc_id=source_doc_id,
    )


def _node_spec(
    node_id: str,
    label: str,
    tier: HierarchyTier,
    hop: int,
    relationship: str,
    territory: str,
    connector: str,
    source_label: str,
    excerpt: str,
    *,
    statutory_id: str | None = None,
    state_code: str | None = None,
    contested: bool = False,
    active_fire: bool = False,
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT,
    valid_from: str = "2024-04-01",
    valid_until: str | None = None,
    ingested_at: str = "2026-12-20T08:00:00Z",
    invalidated_at: str | None = None,
    confidence: float = 0.97,
    source_url: str | None = None,
    conflict_with: ProvenanceConflict | None = None,
    direct_claim_ids: list[str] | None = None,
    inherited_provenance_ids: list[str] | None = None,
    doc_id: str | None = None,
) -> dict[str, Any]:
    return {
        "id": node_id,
        "label": label,
        "tier": tier,
        "hop": hop,
        "relationship": relationship,
        "territory": territory,
        "connector": connector,
        "source_label": source_label,
        "excerpt": excerpt,
        "statutory_id": statutory_id,
        "state_code": state_code,
        "contested": contested,
        "active_fire": active_fire,
        "epistemic": epistemic,
        "valid_from": valid_from,
        "valid_until": valid_until,
        "ingested_at": ingested_at,
        "invalidated_at": invalidated_at,
        "confidence": confidence,
        "source_url": source_url,
        "conflict_with": conflict_with,
        "direct_claim_ids": direct_claim_ids or [],
        "inherited_provenance_ids": inherited_provenance_ids or [],
        "doc_id": doc_id,
    }


def _stk_spec(
    sid: str,
    name: str,
    role: str,
    department: str,
    email: str,
    verified_at: str,
    consent_tag: str,
    excerpt: str,
    *,
    phone: str | None = None,
    stale: bool = False,
    suppressed: bool = False,
    suppression_reason: str | None = None,
    is_minor: bool = False,
    is_champion: bool = False,
    is_blocker: bool = False,
    job_changed: bool = False,
    valid_from: str = "2024-06-01",
    valid_until: str | None = None,
    ingested_at: str = "2026-12-20T09:00:00Z",
    connector: str = "hubspot",
) -> dict[str, Any]:
    return {
        "id": sid,
        "name": name,
        "role": role,
        "department": department,
        "email": email,
        "phone": phone,
        "verified_at": verified_at,
        "consent_tag": consent_tag,
        "excerpt": excerpt,
        "stale": stale,
        "suppressed": suppressed,
        "suppression_reason": suppression_reason,
        "is_minor": is_minor,
        "is_champion": is_champion,
        "is_blocker": is_blocker,
        "job_changed": job_changed,
        "valid_from": valid_from,
        "valid_until": valid_until,
        "ingested_at": ingested_at,
        "connector": connector,
    }


def _build_rich_account(
    *,
    acc_id: str,
    name: str,
    trade_name: str | None = None,
    industry: str,
    region: str,
    owner: str,
    arr: float,
    territory: str,
    group_name: str,
    legal_entity: str,
    pan: str,
    cin: str | None = None,
    gstin: str,
    site_name: str,
    resolution_version: int = 2,
    active_fire: ActiveFireInfo | None = None,
    contested: ContestedClusterInfo | None = None,
    coverage: list[CoverageCheck],
    nodes_spec: list[dict[str, Any]],
    edges_spec: list[tuple[str, str, str, EpistemicKind, str, str, str]],
    stakeholders_spec: list[dict[str, Any]],
    claims_spec: list[tuple[str, str, str, str, EpistemicKind, str, str, str, str, bool, ProvenanceConflict | None]],
    timeline_spec: list[tuple[str, str, str, str, EpistemicKind, str, str, str | None]],
    bom_spec: list[tuple[str, str, int, str, str | None]],
    tender_spec: list[tuple[str, str, str, float, str, str]],
    ticket_spec: list[tuple[str, str, str, str, str, str | None]],
    deal_spec: list[tuple[str, str, float, str, str]],
    comm_spec: list[tuple[str, str, str, str, str]],
    draft_subject: str,
    draft_body: str,
    payment_terms: str = "Net 45",
    old_payment_terms: str = "Net 30",
    old_arr: float | None = None,
    hist_note: str = "Prior FY contract baseline",
) -> AccountRecord:
    prov: dict[str, ProvenanceRecord] = {}
    docs: dict[str, SourceDocumentRecord] = {}
    doc_primary_id = f"doc-{acc_id}-ledger"
    doc_mca_id = f"doc-{acc_id}-mca"

    ledger_body = (
        f"Tally Prime FY24-FY26 Consolidated Extract\n"
        f"Entity: {legal_entity} (PAN: {pan}, GSTIN: {gstin})\n"
        f"Group: {group_name} | Territory: {territory}\n"
        f"Current ARR: INR {arr:.1f} Lakhs | Payment Terms: {payment_terms}\n"
        f"Superseded FY24 baseline: INR {(old_arr if old_arr is not None else round(arr * 0.72, 1)):.1f} Lakhs ({old_payment_terms})\n"
    )
    mca_body = (
        f"Probe42 / MCA Filing Summary\n"
        f"Company: {legal_entity}\n"
        f"CIN: {cin or 'Exempt / LLP / Academic'}\n"
        f"PAN: {pan} | Primary GSTIN: {gstin}\n"
        f"Primary Facility: {site_name}\n"
        f"Verification Status: Active & Reconciled (v{resolution_version})\n"
    )
    docs[doc_primary_id] = SourceDocumentRecord(
        doc_id=doc_primary_id,
        episode_id=u(f"ep:tally_prime:{acc_id}-ledger"),
        source_system="tally_prime",
        title=f"{name} — FY24-FY26 Ledger Export",
        mime_type="text/plain",
        body_text=ledger_body,
        payload_hash=sha(ledger_body),
        valid_from="2024-04-01",
        ingested_at="2026-12-26T08:00:00Z",
    )
    docs[doc_mca_id] = SourceDocumentRecord(
        doc_id=doc_mca_id,
        episode_id=u(f"ep:probe42:{acc_id}-mca"),
        source_system="probe42",
        title=f"{name} — Statutory Hierarchy Filing",
        mime_type="text/plain",
        body_text=mca_body,
        payload_hash=sha(mca_body),
        valid_from="2024-04-01",
        ingested_at="2026-12-24T09:00:00Z",
    )

    graph_nodes: list[GraphNodeData] = []
    group_prov_id: str | None = None
    for idx, ns in enumerate(nodes_spec):
        pid = f"prov-{acc_id}-node-{ns['id']}"
        chosen_doc = ns["doc_id"] or (doc_mca_id if ns["connector"] in {"probe42", "gstn", "tofler"} else doc_primary_id)
        rec = _mk_prov(
            pid,
            ns["connector"],
            ns["source_label"],
            ns["excerpt"],
            epistemic=ns["epistemic"],
            valid_from=ns["valid_from"],
            valid_until=ns["valid_until"],
            ingested_at=ns["ingested_at"],
            invalidated_at=ns["invalidated_at"],
            confidence=ns["confidence"],
            source_url=ns["source_url"],
            conflict_with=ns["conflict_with"],
            source_doc_id=chosen_doc,
        )
        prov[pid] = rec
        if ns["tier"] == HierarchyTier.COMMERCIAL_GROUP:
            group_prov_id = pid
        inherited = list(ns["inherited_provenance_ids"])
        if not inherited and group_prov_id and ns["tier"] != HierarchyTier.COMMERCIAL_GROUP:
            inherited = [group_prov_id]
        graph_nodes.append(
            GraphNodeData(
                id=ns["id"],
                label=ns["label"],
                tier=ns["tier"],
                entity_kind="company",
                statutory_id=ns["statutory_id"],
                state_code=ns["state_code"],
                hop=ns["hop"],  # type: ignore[arg-type]
                relationship=ns["relationship"],
                account_id=acc_id,
                contested=ns["contested"],
                active_fire=ns["active_fire"],
                provenance_id=pid,
                direct_claim_ids=ns["direct_claim_ids"],
                inherited_provenance_ids=inherited,
                valid_from=ns["valid_from"],
                valid_until=ns["valid_until"],
                ingested_at=ns["ingested_at"],
                invalidated_at=ns["invalidated_at"],
                tenant_id=TENANT_ID,
                territory=ns["territory"],
            )
        )

    graph_edges: list[GraphEdgeData] = []
    for idx, (src, dst, label, ep, rkind, vfrom, excerpt) in enumerate(edges_spec, start=1):
        eid = f"e-{acc_id}-{idx}"
        pid = f"prov-{acc_id}-edge-{idx}"
        prov[pid] = _mk_prov(
            pid,
            "probe42" if rkind in {"ownership", "registration"} else "tally_prime",
            f"Relationship Verification: {label}",
            excerpt,
            epistemic=ep,
            valid_from=vfrom,
            ingested_at="2026-12-21T08:00:00Z" if vfrom <= "2026-12-21" else f"{vfrom}T10:00:00Z",
            confidence=0.96 if ep == EpistemicKind.OBSERVED_FACT else 0.78,
            source_doc_id=doc_mca_id if rkind in {"ownership", "registration"} else doc_primary_id,
        )
        graph_edges.append(
            GraphEdgeData(
                id=eid,
                source=src,
                target=dst,
                label=label,
                epistemic=ep,
                relationship_kind=rkind,
                provenance_id=pid,
                confidence=0.96 if ep == EpistemicKind.OBSERVED_FACT else 0.78,
                valid_from=vfrom,
                ingested_at="2026-12-21T08:00:00Z" if vfrom <= "2026-12-21" else f"{vfrom}T10:00:00Z",
            )
        )

    stakeholders: list[Stakeholder] = []
    for ss in stakeholders_spec:
        pid = f"prov-{acc_id}-stk-{ss['id']}"
        prov[pid] = _mk_prov(
            pid,
            ss["connector"],
            f"Contact Verification ({ss['name']})",
            ss["excerpt"],
            valid_from=ss["valid_from"],
            valid_until=ss["valid_until"],
            ingested_at=ss["ingested_at"],
            confidence=0.95 if not ss["stale"] else 0.71,
            source_doc_id=doc_primary_id,
        )
        stakeholders.append(
            Stakeholder(
                id=ss["id"],
                name=ss["name"],
                role=ss["role"],
                department=ss["department"],
                email=ss["email"],
                phone=ss["phone"],
                last_verified_at=ss["verified_at"],
                stale_over_90d=ss["stale"],
                suppressed=ss["suppressed"],
                suppression_reason=ss["suppression_reason"],
                consent_tag=ss["consent_tag"],
                provenance_id=pid,
                is_minor_or_b2c_student=ss["is_minor"],
                is_champion=ss["is_champion"],
                is_blocker=ss["is_blocker"],
                job_changed=ss["job_changed"],
                valid_from=ss["valid_from"],
                valid_until=ss["valid_until"],
                ingested_at=ss["ingested_at"],
            )
        )

    claims: list[ClaimItem] = []
    for cid, label, val, cat, ep, connector, slabel, vfrom, excerpt, stale, conflict in claims_spec:
        pid = f"prov-{acc_id}-clm-{cid}"
        prov[pid] = _mk_prov(
            pid,
            connector,
            slabel,
            excerpt,
            epistemic=ep,
            valid_from=vfrom,
            ingested_at="2026-12-26T08:30:00Z" if vfrom <= "2026-12-26" else f"{vfrom}T10:00:00Z",
            confidence=0.98 if ep == EpistemicKind.OBSERVED_FACT else 0.76,
            conflict_with=conflict,
            source_doc_id=doc_primary_id if connector == "tally_prime" else doc_mca_id,
        )
        claims.append(
            ClaimItem(
                id=cid,
                label=label,
                value=val,
                category=cat,  # type: ignore[arg-type]
                epistemic=ep,
                stale_over_90d=stale,
                last_verified_at=vfrom,
                provenance_id=pid,
                valid_from=vfrom,
                ingested_at="2026-12-26T08:30:00Z" if vfrom <= "2026-12-26" else f"{vfrom}T10:00:00Z",
            )
        )

    # Guarantee every node has at least one direct_claim_id linking to the account's primary claim
    if claims:
        for i, gn in enumerate(graph_nodes):
            if not gn.direct_claim_ids:
                gn.direct_claim_ids = [claims[min(i, len(claims) - 1)].id]

    timeline: list[TimelineEvent] = []
    for idx, (tdate, cat, title, summary, ep, connector, excerpt, vuntil) in enumerate(timeline_spec, start=1):
        pid = f"prov-{acc_id}-tl-{idx}"
        # Retroactive recording demo on superseded/early records
        ing = f"{tdate}T10:00:00Z"
        inv_at = None
        if vuntil is not None:
            ing = "2025-07-15T12:00:00Z" if tdate < "2025-07-15" else f"{tdate}T12:00:00Z"
            inv_at = "2026-04-01T00:00:00Z"
        prov[pid] = _mk_prov(
            pid,
            connector,
            f"Timeline Entry — {title}",
            excerpt,
            epistemic=ep,
            valid_from=tdate,
            valid_until=vuntil,
            ingested_at=ing,
            invalidated_at=inv_at,
            source_doc_id=doc_primary_id,
        )
        timeline.append(
            TimelineEvent(
                id=f"tl-{acc_id}-{idx}",
                date=tdate,
                category=cat,  # type: ignore[arg-type]
                title=title,
                summary=summary,
                epistemic=ep,
                provenance_id=pid,
                valid_from=tdate,
                valid_until=vuntil,
                ingested_at=ing,
                invalidated_at=inv_at,
            )
        )

    # Invoices (historical superseded FY25 + active FY26)
    base_old = old_arr if old_arr is not None else round(arr * 0.72, 1)
    inv_old_pid = f"prov-{acc_id}-inv-fy25"
    inv_cur_pid = f"prov-{acc_id}-inv-fy26"
    prov[inv_old_pid] = _mk_prov(
        inv_old_pid,
        "tally_prime",
        f"Tally FY25 Invoice ({name})",
        f"Historical FY25 billed total INR {base_old:.1f} Lakhs under {old_payment_terms}. Closed prior to FY26 renewal.",
        valid_from="2024-05-15",
        valid_until="2025-05-15",
        ingested_at="2024-06-10T09:00:00Z",
        invalidated_at="2026-04-01T00:00:00Z",
        source_doc_id=doc_primary_id,
    )
    prov[inv_cur_pid] = _mk_prov(
        inv_cur_pid,
        "tally_prime",
        f"Tally FY26 Invoice ({name})",
        f"Active FY26 invoice ledger INR {arr:.1f} Lakhs against GSTIN {gstin}, terms {payment_terms}.",
        valid_from="2026-04-12",
        ingested_at="2026-05-03T10:30:00Z",
        source_doc_id=doc_primary_id,
    )
    invoices = [
        InvoiceRecord(
            id=f"inv-{acc_id}-fy25",
            number=f"INV-2425-{acc_id[:4].upper()}",
            amount_inr_lakhs=base_old,
            status="paid",
            issued_at="2024-05-15",
            due_at="2024-06-14",
            gstin=gstin,
            valid_from="2024-05-15",
            valid_until="2025-05-15",
            ingested_at="2024-06-10T09:00:00Z",
            invalidated_at="2026-04-01T00:00:00Z",
            provenance_id=inv_old_pid,
        ),
        InvoiceRecord(
            id=f"inv-{acc_id}-fy26",
            number=f"INV-2627-{acc_id[:4].upper()}",
            amount_inr_lakhs=arr,
            status="open" if active_fire and active_fire.has_fire else "paid",
            issued_at="2026-04-12",
            due_at="2026-06-11",
            gstin=gstin,
            valid_from="2026-04-12",
            ingested_at="2026-05-03T10:30:00Z",
            provenance_id=inv_cur_pid,
        ),
    ]

    # Contracts (superseded FY24-25 + active FY26-27)
    ctr_old_pid = f"prov-{acc_id}-ctr-fy25"
    ctr_cur_pid = f"prov-{acc_id}-ctr-fy26"
    prov[ctr_old_pid] = _mk_prov(
        ctr_old_pid,
        "hubspot",
        f"Superseded FY24-25 MSA ({name})",
        f"{hist_note}: INR {base_old:.1f} Lakhs, {old_payment_terms}. Retroactively amended in July 2025.",
        valid_from="2024-04-01",
        valid_until="2026-03-31",
        ingested_at="2025-07-15T11:00:00Z",
        invalidated_at="2026-04-01T00:00:00Z",
        source_doc_id=doc_primary_id,
    )
    prov[ctr_cur_pid] = _mk_prov(
        ctr_cur_pid,
        "tally_prime",
        f"Active FY26-27 Supply MSA ({name})",
        f"Signed FY26-27 supply agreement for INR {arr:.1f} Lakhs under {payment_terms}.",
        valid_from="2026-04-01",
        ingested_at="2026-04-05T08:00:00Z",
        source_doc_id=doc_primary_id,
    )
    contracts = [
        ContractRecord(
            id=f"ctr-{acc_id}-fy25",
            title=f"{name} FY24-25 Baseline Agreement",
            value_inr_lakhs=base_old,
            status="superseded",
            start_date="2024-04-01",
            end_date="2026-03-31",
            payment_terms=old_payment_terms,
            valid_from="2024-04-01",
            valid_until="2026-03-31",
            ingested_at="2025-07-15T11:00:00Z",
            invalidated_at="2026-04-01T00:00:00Z",
            provenance_id=ctr_old_pid,
        ),
        ContractRecord(
            id=f"ctr-{acc_id}-fy26",
            title=f"{name} FY26-27 Supply MSA",
            value_inr_lakhs=arr,
            status="active",
            start_date="2026-04-01",
            end_date="2027-03-31",
            payment_terms=payment_terms,
            valid_from="2026-04-01",
            ingested_at="2026-04-05T08:00:00Z",
            provenance_id=ctr_cur_pid,
        ),
    ]

    deals: list[DealRecord] = []
    for i, (dtitle, stage, damt, exp_close, vfrom) in enumerate(deal_spec, start=1):
        dpid = f"prov-{acc_id}-deal-{i}"
        prov[dpid] = _mk_prov(
            dpid,
            "hubspot",
            f"HubSpot Deal — {dtitle}",
            f"Stage {stage}, value INR {damt:.1f} Lakhs, target close {exp_close}.",
            valid_from=vfrom,
            ingested_at=f"{vfrom}T12:00:00Z",
            source_doc_id=doc_primary_id,
        )
        deals.append(
            DealRecord(
                id=f"deal-{acc_id}-{i}",
                title=dtitle,
                stage=stage,  # type: ignore[arg-type]
                amount_inr_lakhs=damt,
                expected_close=exp_close,
                valid_from=vfrom,
                ingested_at=f"{vfrom}T12:00:00Z",
                provenance_id=dpid,
            )
        )

    tickets: list[SupportTicketRecord] = []
    for i, (tref, sev, status, summary, opened, resolved) in enumerate(ticket_spec, start=1):
        tpid = f"prov-{acc_id}-tkt-{i}"
        prov[tpid] = _mk_prov(
            tpid,
            "zendesk",
            f"Zendesk {tref}",
            f"[{sev}] {status.upper()}: {summary}",
            valid_from=opened,
            valid_until=resolved,
            ingested_at=f"{opened}T14:00:00Z",
            source_doc_id=doc_primary_id,
        )
        tickets.append(
            SupportTicketRecord(
                id=f"tkt-{acc_id}-{i}",
                ticket_ref=tref,
                severity=sev,  # type: ignore[arg-type]
                status=status,  # type: ignore[arg-type]
                summary=summary,
                opened_at=opened,
                resolved_at=resolved,
                valid_from=opened,
                valid_until=resolved,
                ingested_at=f"{opened}T14:00:00Z",
                provenance_id=tpid,
            )
        )

    bom_items: list[BomItemRecord] = []
    for i, (pn, desc, qty, lc, repl) in enumerate(bom_spec, start=1):
        bpid = f"prov-{acc_id}-bom-{i}"
        prov[bpid] = _mk_prov(
            bpid,
            "zendesk",
            f"BOM Part — {pn}",
            f"{qty}x {pn} ({desc}) lifecycle={lc}" + (f", swap->{repl}" if repl else ""),
            valid_from="2026-09-10",
            ingested_at="2026-12-22T09:15:00Z",
            source_doc_id=doc_primary_id,
        )
        bom_items.append(
            BomItemRecord(
                id=f"bom-{acc_id}-{i}",
                part_number=pn,
                description=desc,
                quantity=qty,
                lifecycle_status=lc,  # type: ignore[arg-type]
                replacement_part=repl,
                valid_from="2026-09-10",
                ingested_at="2026-12-22T09:15:00Z",
                provenance_id=bpid,
            )
        )

    tenders: list[TenderRecord] = []
    for i, (ref_id, portal, ttitle, val, tstatus, pub_at) in enumerate(tender_spec, start=1):
        ndpid = f"prov-{acc_id}-tnd-{i}"
        prov[ndpid] = _mk_prov(
            ndpid,
            "gem",
            f"{portal} Tender {ref_id}",
            f"{ttitle} — INR {val:.1f} Lakhs ({tstatus}).",
            valid_from=pub_at,
            ingested_at=f"{pub_at}T15:00:00Z",
            source_url=f"https://gem.gov.in/reference/{ref_id.split('/')[-1]}",
            source_doc_id=doc_mca_id,
        )
        tenders.append(
            TenderRecord(
                id=f"tnd-{acc_id}-{i}",
                reference_id=ref_id,
                portal=portal,
                title=ttitle,
                value_inr_lakhs=val,
                status=tstatus,  # type: ignore[arg-type]
                published_at=pub_at,
                valid_from=pub_at,
                ingested_at=f"{pub_at}T15:00:00Z",
                provenance_id=ndpid,
            )
        )

    comms: list[CommunicationRecord] = []
    for i, (channel, direction, subj, excerpt, occ) in enumerate(comm_spec, start=1):
        cpid = f"prov-{acc_id}-com-{i}"
        occ_date = occ[:10]
        prov[cpid] = _mk_prov(
            cpid,
            "hubspot" if channel in {"email", "call", "meeting"} else "whatsapp",
            f"{channel.title()} — {subj}",
            excerpt,
            valid_from=occ_date,
            ingested_at=occ,
            source_doc_id=doc_primary_id,
        )
        comms.append(
            CommunicationRecord(
                id=f"com-{acc_id}-{i}",
                channel=channel,  # type: ignore[arg-type]
                direction=direction,  # type: ignore[arg-type]
                subject=subj,
                excerpt=excerpt,
                contact_id=stakeholders[0].id if stakeholders else None,
                occurred_at=occ,
                valid_from=occ_date,
                ingested_at=occ,
                provenance_id=cpid,
            )
        )

    return AccountRecord(
        id=acc_id,
        name=name,
        trade_name=trade_name,
        industry=industry,
        region=region,
        owner=owner,
        arr_inr_lakhs=arr,
        tenant_id=TENANT_ID,
        territory=territory,
        hierarchy=HierarchyInfo(
            commercial_group=group_name,
            legal_entity=legal_entity,
            pan=pan,
            cin=cin,
            gstin=gstin,
            site_name=site_name,
        ),
        active_fire=active_fire or ActiveFireInfo(has_fire=False),
        contested_cluster=contested or ContestedClusterInfo(is_contested=False, resolution_version=resolution_version),
        coverage_checks=coverage,
        claims=claims,
        stakeholders=stakeholders,
        graph_nodes=graph_nodes,
        graph_edges=graph_edges,
        timeline=timeline,
        provenance=prov,
        draft_outreach=DraftOutreach(
            subject=draft_subject,
            body=draft_body,
            target_stakeholder_id=stakeholders[0].id if stakeholders else "stk-none",
        ),
        invoices=invoices,
        contracts=contracts,
        deals=deals,
        tickets=tickets,
        bom_items=bom_items,
        tenders=tenders,
        communications=comms,
        source_documents=docs,
    )


def build_accounts() -> list[AccountRecord]:
    # Conglomerate 1: Bajaj Engineering Holdings (2 accounts)
    bpr = _build_rich_account(
        acc_id="bajaj-precision-robotics",
        name="Bajaj Precision Robotics Pvt. Ltd.",
        trade_name="Bajaj Robotics Chakan",
        industry="Industrial Automation & Cobots",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr=48.5,
        old_arr=34.0,
        territory="MH-27",
        group_name="Bajaj Engineering Holdings",
        legal_entity="Bajaj Precision Robotics Pvt. Ltd.",
        pan="AABCB4821K",
        cin="U29100PN2018PTC176420",
        gstin="27AABCB4821K1Z4",
        site_name="Chakan MIDC Phase II Plant",
        resolution_version=4,
        payment_terms="Net 60",
        old_payment_terms="Net 45",
        active_fire=ActiveFireInfo(
            has_fire=True,
            ticket_id="ZENDESK-8841",
            severity="P1",
            summary="P1 Line-Down Escalation: 48V BLDC servo controller thermal fault on Chakan assembly cell 3.",
        ),
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-25"),
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-25"),
            CoverageCheck(source="LinkedIn Live API", state=CheckCoverageState.NOT_CHECKED),
        ],
        nodes_spec=[
            _node_spec("bpr-group", "Bajaj Engineering Holdings", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "MH-27", "probe42", "MCA Ultimate Parent Schedule", "Parent holding registry listing Bajaj Precision Robotics & Bajaj Automation Research Labs as wholly-owned subsidiaries.", source_url="https://probe42.in/reference/bajaj-holdings"),
            _node_spec("bpr-legal", "Bajaj Precision Robotics Pvt. Ltd.", HierarchyTier.LEGAL_ENTITY, 0, "focal", "MH-27", "probe42", "MCA CIN U29100PN2018PTC176420", "Incorporated 2018 in Pune; FY25 audited revenue INR 142 Cr; zero director disqualifications.", statutory_id="AABCB4821K", state_code="27", active_fire=True, direct_claim_ids=["claim-bpr-mca"]),
            _node_spec("bpr-gst-mh", "Pune MH-27 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "MH-27", "gstn", "GSTN 27AABCB4821K1Z4", "Primary Maharashtra manufacturing GSTIN filing monthly GSTR-3B on time (INR 29.5L FY26).", statutory_id="27AABCB4821K1Z4", state_code="27", direct_claim_ids=["claim-bpr-erp"]),
            _node_spec("bpr-gst-ka", "Bengaluru KA-29 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "KA-BLR", "gstn", "GSTN 29AABCB4821K1Z0", "Karnataka branch GSTIN matched via PAN AABCB4821K (INR 12.2L FY26 R&D rigs).", statutory_id="29AABCB4821K1Z0", state_code="29", valid_from="2025-10-08", ingested_at="2025-10-10T08:00:00Z"),
            _node_spec("bpr-gst-tn", "Chennai TN-33 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "TN-33", "gstn", "GSTN 33AABCB4821K1Z8", "Tamil Nadu service & spares depot GSTIN (INR 6.8L FY26).", statutory_id="33AABCB4821K1Z8", state_code="33"),
            _node_spec("bpr-site-chakan", "Chakan Phase II Plant", HierarchyTier.SITE_OR_LAB, 2, "site", "MH-27", "zendesk", "Chakan Assembly Cell 3 Ops Log", "High-volume cobot servo assembly line currently impacted by P1 ZENDESK-8841 thermal fault.", state_code="27", active_fire=True, direct_claim_ids=["claim-bpr-bom", "claim-bpr-inf"]),
            _node_spec("bpr-site-blr", "Peenya Integration Lab", HierarchyTier.SITE_OR_LAB, 2, "site", "KA-BLR", "hubspot", "FAE Visit Report — Peenya", "Prototyping cell validating Jetson Orin carrier PCB revision B for Q1 pilot.", state_code="29"),
            _node_spec("bpr-site-chn", "Sriperumbudur Field Depot", HierarchyTier.SITE_OR_LAB, 2, "site", "TN-33", "tally_prime", "Dispatch Register TN-33", "Regional spares & retrofit depot serving southern automotive OEM customers.", state_code="33", valid_from="2025-03-01"),
            _node_spec("bpr-sib-lab", "Bajaj Automation Research Labs", HierarchyTier.LEGAL_ENTITY, 2, "sibling_entity", "KA-BLR", "probe42", "MCA Sister Entity Filing", "Sister R&D subsidiary sharing engineering leadership (Priya Nair) under Bajaj Engineering Holdings.", statutory_id="AADCB9910F", state_code="29"),
        ],
        edges_spec=[
            ("bpr-group", "bpr-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "MCA SH-7 confirms Bajaj Engineering Holdings owns 99.9% equity."),
            ("bpr-group", "bpr-sib-lab", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Sister R&D entity linked under same holding group."),
            ("bpr-legal", "bpr-gst-mh", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Primary GSTIN 27AABCB4821K1Z4 registered under PAN AABCB4821K."),
            ("bpr-legal", "bpr-gst-ka", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2025-10-08", "Karnataka branch GSTIN added after stewardship PAN match."),
            ("bpr-legal", "bpr-gst-tn", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2025-03-01", "Chennai spares depot GSTIN registered."),
            ("bpr-gst-mh", "bpr-site-chakan", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Chakan Phase II invoices billed under MH-27 GSTIN."),
            ("bpr-gst-ka", "bpr-site-blr", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-10-08", "Peenya R&D purchases billed under KA-29 GSTIN."),
            ("bpr-gst-tn", "bpr-site-chn", "operates", EpistemicKind.AI_INFERENCE, "operations", "2025-03-01", "Shipping lane inference ties Sriperumbudur depot to TN-33 GSTIN."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-bpr-1", "Suresh Kulkarni", "VP Manufacturing & Automation", "Operations", "s.kulkarni@bajajrobotics.in", "2026-12-18", "DPDP Sec 3(c)(ii) B2B Legitimate", "Executive sponsor confirming Chakan line-3 thermal escalation priority.", phone="+919820112233", is_champion=True),
            _stk_spec("stk-bpr-2", "Priya Nair", "Principal Embedded Systems Lead", "Engineering", "p.nair@bajajrobotics.in", "2026-12-22", "DPDP Sec 3(c)(ii) B2B Legitimate", "Authored Rev-C 250-unit servo drive BOM submission.", is_champion=True),
            _stk_spec("stk-bpr-3", "Rajiv Deshpande", "Finance Controller", "Finance", "r.deshpande@bajajrobotics.in", "2026-07-02", "DPDP Notice v2.1 (mr)", "Last invoice terms verification July 2026 (stale >90d).", stale=True, is_blocker=True),
            _stk_spec("stk-bpr-4", "Amitabh Joshi", "Former Procurement Head", "Procurement", "a.joshi@bajajrobotics.in", "2026-06-10", "DPDP Suppressed", "SMTP 550 5.1.1 hard bounce recorded; globally suppressed.", stale=True, suppressed=True, suppression_reason="Hard bounce (550 5.1.1) — Global Suppression Active"),
            _stk_spec("stk-bpr-5", "Kiran Patil", "Plant Reliability Manager", "Operations", "k.patil@bajajrobotics.in", "2026-12-27", "DPDP Sec 3(c)(ii) B2B Legitimate", "Primary ticket reporter on ZENDESK-8841 servo thermal fault.", connector="zendesk"),
            _stk_spec("stk-bpr-6", "Meenakshi Rao", "Strategic Sourcing Lead", "Procurement", "m.rao@bajajrobotics.in", "2026-11-30", "DPDP Sec 3(c)(ii) B2B Legitimate", "Stepped in after Amitabh Joshi departure for Q1 BOM RFQ."),
        ],
        claims_spec=[
            ("claim-bpr-bom", "Prototype-to-Production Stage", "DFM Pilot 250-unit Q1 Servo Drive BOM (JETSON-AGX-XAVIER, STM32F407VG, TI-LM2596)", "technical", EpistemicKind.OBSERVED_FACT, "zendesk", "BOM Submission & FAE Notes", "2026-12-22", "Datasheet sample -> Jetson dev-kit -> custom PCB -> DFM pilot 250-unit Q1 BOM.", False, None),
            ("claim-bpr-erp", "FY26 Tally Invoiced Spend", "INR 48.5 Lakhs across 3 GSTIN branches (MH-27, KA-29, TN-33); Net 60 vs CRM Net 45", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-26", "INR 48.5 Lakhs invoiced across 3 GSTIN branches. Payment terms: Net 60.", False, ProvenanceConflict(source_label="HubSpot CRM", value="Net 45", ingested_at="2026-12-18T11:20:00Z", excerpt="Account terms recorded as Net 45 in FY26 renewal deal.")),
            ("claim-bpr-mca", "MCA Filing Status", "Active · CIN U29100PN2018PTC176420 · FY25 audited revenue INR 142 Cr", "statutory", EpistemicKind.OBSERVED_FACT, "probe42", "Probe42 MCA Statutory Filing", "2026-12-25", "CIN U29100PN2018PTC176420 active; paid-up capital INR 18 Cr; revenue INR 142 Cr.", False, None),
            ("claim-bpr-inf", "Failure Root-Cause Hypothesis", "Regenerative braking spikes >55C ambient driving MOSFET thermal derating", "signal", EpistemicKind.AI_INFERENCE, "internal_llm", "Synthesis Inference (Review Required)", "2026-12-27", "Thermal fault clusters correlate with sustained 48V regenerative braking loads above 55C ambient.", False, None),
        ],
        timeline_spec=[
            ("2024-04-01", "Commercial", "FY24-25 supply agreement signed", "Initial INR 34.0L Net 45 baseline contract covering Chakan line 1-2.", EpistemicKind.OBSERVED_FACT, "hubspot", "Signed FY24-25 MSA PDF (INR 34.0L, Net 45) later superseded in FY26.", "2026-03-31"),
            ("2024-11-18", "Statutory", "FY24 MCA audit reconciled", "Audited FY24 revenue INR 98 Cr confirmed via Probe42.", EpistemicKind.OBSERVED_FACT, "probe42", "Probe42 FY24 financial snapshot attached.", None),
            ("2025-10-08", "Stewardship", "KA-29 GSTIN branch linked", "Resolution version bumped 2 -> 4 after deterministic PAN match.", EpistemicKind.OBSERVED_FACT, "gstn", "Merged 29AABCB4821K1Z0 via shared PAN AABCB4821K.", None),
            ("2026-04-12", "Commercial", "FY26 renewal executed at INR 48.5L", "Stepped up to 3 GSTIN branches with Net 60 Tally schedule.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally voucher confirms INR 48.5L annual commitment.", None),
            ("2026-12-22", "Commercial", "DFM pilot 250-unit BOM submitted", "Includes JETSON-AGX-XAVIER (EOL), STM32F407VG (NRND), TI-LM2596 (NRND).", EpistemicKind.OBSERVED_FACT, "zendesk", "Rev-C BOM attached to engineering email.", None),
            ("2026-12-27", "Support", "P1 ZENDESK-8841 opened", "Chakan line-down 48V BLDC servo thermal fault; commercial pitch paused.", EpistemicKind.OBSERVED_FACT, "zendesk", "P1 ticket opened by Kiran Patil on assembly cell 3.", None),
        ],
        bom_spec=[
            ("JETSON-AGX-XAVIER", "Edge AI Compute Module", 250, "EOL", "JETSON-AGX-ORIN-32"),
            ("STM32F407VG", "BLDC Motion MCU", 500, "NRND", "STM32G474RE"),
            ("TI-LM2596", "Step-Down Voltage Regulator", 750, "NRND", "TI-TPS54331"),
        ],
        tender_spec=[],
        ticket_spec=[
            ("ZENDESK-8841", "P1", "open", "48V BLDC servo controller thermal fault on Chakan assembly cell 3.", "2026-12-27", None),
            ("ZENDESK-7402", "P2", "resolved", "CAN bus termination mismatch on Peenya test rig.", "2025-09-14", "2025-09-20"),
        ],
        deal_spec=[("Q1 250-unit Servo Drive Expansion", "negotiation", 26.0, "2027-02-15", "2026-10-10")],
        comm_spec=[
            ("email", "inbound", "Rev-C BOM & Thermal Derating Question", "Priya Nair requested Orin replacement pinout before Q1 freeze.", "2026-12-22T09:15:00Z"),
            ("call", "outbound", "P1 War-Room Triage Call", "Engineering committed firmware v4.2.1 thermal cap bench check.", "2026-12-27T11:30:00Z"),
        ],
        draft_subject="Hold pending ZENDESK-8841 resolution",
        draft_body="Sharing thermal mitigation firmware notes with Engineering first; commercial expansion held until P1 closes.",
    )

    bal = _build_rich_account(
        acc_id="bajaj-automation-labs",
        name="Bajaj Automation Research Labs Pvt. Ltd.",
        trade_name="Bajaj R&D Bengaluru",
        industry="Industrial Automation & Robotics R&D",
        region="Bengaluru, Karnataka (KA-BLR)",
        owner="Ananya Iyer",
        arr=29.0,
        old_arr=18.5,
        territory="KA-BLR",
        group_name="Bajaj Engineering Holdings",
        legal_entity="Bajaj Automation Research Labs Pvt. Ltd.",
        pan="AADCB9910F",
        cin="U73100KA2021PTC149880",
        gstin="29AADCB9910F1Z1",
        site_name="Electronic City Phase I R&D Lab",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-25"),
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-24"),
        ],
        nodes_spec=[
            _node_spec("bal-group", "Bajaj Engineering Holdings (R&D Rollup)", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "KA-BLR", "probe42", "MCA Holding Subsidiary Schedule", "Parent group ownership disclosure covering Bengaluru R&D entity."),
            _node_spec("bal-legal", "Bajaj Automation Research Labs", HierarchyTier.LEGAL_ENTITY, 0, "focal", "KA-BLR", "probe42", "MCA CIN U73100KA2021PTC149880", "R&D entity registered 2021 in Bengaluru with focus on cobot autonomy.", statutory_id="AADCB9910F", state_code="29"),
            _node_spec("bal-gst-ka", "Bengaluru Lab KA-29 GSTIN", HierarchyTier.TAX_UNIT, 1, "tax_unit", "KA-BLR", "gstn", "GSTN 29AADCB9910F1Z1", "Active Karnataka GSTIN for Electronic City R&D prototype procurement.", statutory_id="29AADCB9910F1Z1", state_code="29"),
            _node_spec("bal-site-ec", "Electronic City R&D Lab", HierarchyTier.SITE_OR_LAB, 2, "site", "KA-BLR", "hubspot", "HubSpot Engineering Visit Log", "Custom carrier PCB & Gerber review lab evaluating Jetson Orin kits.", state_code="29"),
            _node_spec("bal-site-hil", "Whitefield HIL Test Bay", HierarchyTier.SITE_OR_LAB, 2, "site", "KA-BLR", "tally_prime", "Dispatch Slip HIL-2026", "Hardware-in-the-loop simulation test bay opened June 2025.", state_code="29", valid_from="2025-06-15"),
        ],
        edges_spec=[
            ("bal-group", "bal-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Parent ownership confirmed via MCA filings."),
            ("bal-legal", "bal-gst-ka", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "GSTIN 29AADCB9910F1Z1 mapped to PAN AADCB9910F."),
            ("bal-gst-ka", "bal-site-ec", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Lab consumables billed to Electronic City site."),
            ("bal-gst-ka", "bal-site-hil", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-06-15", "HIL bay test rigs billed under KA-29 GSTIN."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-bal-1", "Priya Nair", "Shared Principal Embedded Lead", "Engineering", "p.nair@bajajrobotics.in", "2026-12-22", "DPDP Sec 3(c)(ii) B2B Legitimate", "Cross-subsidiary architecture owner across Chakan & Bengaluru.", is_champion=True),
            _stk_spec("stk-bal-2", "Dr. Neha Gokhale", "Former Robotics Architect (Moved -> Kavach EV)", "Engineering", "n.gokhale@kavachev.in", "2026-12-19", "DPDP Sec 3(c)(ii) B2B Legitimate", "Job change tracked Oct 2025 from Bajaj R&D to Kavach EV.", is_champion=True, job_changed=True, valid_from="2024-06-01", valid_until="2025-10-15"),
            _stk_spec("stk-bal-3", "Siddharth Joshi", "Lab Procurement Specialist", "Procurement", "s.joshi@bajajlabs.in", "2026-11-12", "DPDP Sec 3(c)(ii) B2B Legitimate", "Processes prototype PCB POs for Electronic City lab."),
            _stk_spec("stk-bal-4", "Aparna Kulkarni", "R&D Finance Analyst", "Finance", "a.kulkarni@bajajlabs.in", "2026-08-01", "DPDP Notice v2.1 (en)", "FY26 lab budget check >90d ago.", stale=True),
        ],
        claims_spec=[
            ("claim-bal-1", "Prototype Stage", "Dev-kit evaluation -> custom PCB enclosure & Gerber review", "technical", EpistemicKind.OBSERVED_FACT, "hubspot", "HubSpot Engineering Notes", "2026-12-21", "Custom carrier enclosure & Gerber review completed Dec 2026.", False, None),
            ("claim-bal-2", "FY26 Lab Spend", "INR 29.0 Lakhs across prototyping & test rigs", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-25", "INR 29.0L invoiced to Electronic City lab.", False, None),
        ],
        timeline_spec=[
            ("2024-05-01", "Commercial", "FY24 lab tooling retainer", "Initial INR 18.5L dev-kit evaluation agreement.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Old FY24 lab retainer superseded by FY26 expansion.", "2026-03-31"),
            ("2025-06-15", "Commercial", "Whitefield HIL bay commissioned", "Added second Bengaluru robotics validation site.", EpistemicKind.OBSERVED_FACT, "hubspot", "HIL test bay purchase order logged.", None),
            ("2025-10-15", "Stewardship", "Champion move detected: Dr. Neha Gokhale", "Moved to Kavach EV Powertrains — 1-hop warm intro created.", EpistemicKind.OBSERVED_FACT, "hubspot", "Email bounce & LinkedIn career change cross-verified.", None),
            ("2026-12-21", "Commercial", "Gerber & custom PCB review logged", "Moved from Jetson dev-kit into custom carrier enclosure.", EpistemicKind.OBSERVED_FACT, "hubspot", "Gerber v2 package logged by FAE.", None),
        ],
        bom_spec=[("JETSON-ORIN-NX-16", "Autonomy Dev Module", 15, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[("ZENDESK-8105", "P3", "resolved", "SDK driver package checksum inquiry.", "2026-08-05", "2026-08-06")],
        deal_spec=[("Shared Carrier PCB Standardization", "proposal", 14.5, "2027-03-10", "2026-11-20")],
        comm_spec=[("meeting", "outbound", "Carrier PCB Design Review", "Discussed sharing Chakan thermal pad stackup with Bengaluru lab.", "2026-12-21T15:00:00Z")],
        draft_subject="Coordinate Chakan + Bengaluru DFM library",
        draft_body="Proposing shared Orin carrier review across Bajaj Engineering Holdings sites.",
    )

    # Conglomerate 2: Kavach Mobility Group (2 accounts)
    kav = _build_rich_account(
        acc_id="kavach-ev-powertrains",
        name="Kavach EV Powertrains Pvt. Ltd.",
        trade_name="Kavach Powertrains Hosur",
        industry="EV Powertrain & Robotics",
        region="Hosur, Tamil Nadu (TN-33)",
        owner="Ananya Iyer",
        arr=62.0,
        old_arr=41.0,
        territory="TN-33",
        group_name="Kavach Mobility Group",
        legal_entity="Kavach EV Powertrains Pvt. Ltd.",
        pan="AADCK7192M",
        cin="U34100TN2020PTC138810",
        gstin="33AADCK7192M1Z2",
        site_name="Hosur Phase I Assembly",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-20"),
        ],
        nodes_spec=[
            _node_spec("kav-grp", "Kavach Mobility Group", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "TN-33", "probe42", "MCA Group Structure Filing", "Kavach Mobility Group consolidates EV Powertrains (TN) and Battery Thermal (KA)."),
            _node_spec("kav-legal", "Kavach EV Powertrains Pvt. Ltd.", HierarchyTier.LEGAL_ENTITY, 0, "focal", "TN-33", "probe42", "MCA CIN U34100TN2020PTC138810", "EV traction controller OEM incorporated 2020, Hosur.", statutory_id="AADCK7192M", state_code="33"),
            _node_spec("kav-gst", "Hosur TN-33 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "TN-33", "gstn", "GSTN 33AADCK7192M1Z2", "Active Tamil Nadu GSTIN billing INR 62.0L FY26.", statutory_id="33AADCK7192M1Z2", state_code="33"),
            _node_spec("kav-site", "Hosur Phase I Assembly", HierarchyTier.SITE_OR_LAB, 2, "site", "TN-33", "hubspot", "Hosur Plant Audit", "1000-unit Q2 traction drive kitting facility.", state_code="33"),
            _node_spec("kav-site-test", "Hosur Dynamometer Cell 2", HierarchyTier.SITE_OR_LAB, 2, "site", "TN-33", "gem", "GeM Inspection Annex", "End-of-line 48V traction motor dyno validation cell.", state_code="33", valid_from="2025-08-01"),
            _node_spec("kav-sib-bat", "Kavach Battery Thermal Systems", HierarchyTier.LEGAL_ENTITY, 2, "sibling_entity", "KA-BLR", "probe42", "Sibling Entity Record", "Sister battery cooling entity under Kavach Mobility Group.", statutory_id="AADCK7193N", state_code="29"),
        ],
        edges_spec=[
            ("kav-grp", "kav-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Group owns EV Powertrains subsidiary."),
            ("kav-grp", "kav-sib-bat", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Group owns Battery Thermal sister entity."),
            ("kav-legal", "kav-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Primary GSTIN 33AADCK7192M1Z2 linked."),
            ("kav-gst", "kav-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Assembly orders shipped to Hosur Phase I."),
            ("kav-gst", "kav-site-test", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-08-01", "Dyno cell instrumentation billed under TN-33."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-kav-1", "Vikram Menon", "Head of Power Electronics", "Engineering", "v.menon@kavachev.in", "2026-12-20", "DPDP Sec 3(c)(ii) B2B Legitimate", "Technical lead for 48V inverter qualification.", is_champion=True),
            _stk_spec("stk-kav-2", "Dr. Neha Gokhale", "VP Autonomy & Controls", "Engineering", "n.gokhale@kavachev.in", "2026-12-22", "DPDP Sec 3(c)(ii) B2B Legitimate", "Joined from Bajaj Automation Labs in Oct 2025 (champion move).", is_champion=True, job_changed=True, valid_from="2025-10-16"),
            _stk_spec("stk-kav-3", "Kavita Sundaram", "Head of Strategic Sourcing", "Procurement", "k.sundaram@kavachev.in", "2026-12-17", "DPDP Notice v2.1 (ta)", "Runs GeM #884210 vendor empanelment."),
            _stk_spec("stk-kav-4", "Ramesh Narayanan", "CFO", "Finance", "r.narayanan@kavachev.in", "2026-12-10", "DPDP Sec 3(c)(ii) B2B Legitimate", "Approved INR 62L FY26 rate card."),
            _stk_spec("stk-kav-5", "Deepak Rao", "Plant Operations Director", "Operations", "d.rao@kavachev.in", "2026-12-15", "DPDP Sec 3(c)(ii) B2B Legitimate", "Owns Q2 1000-unit ramp readiness."),
        ],
        claims_spec=[
            ("claim-kav-gem", "Active GeM Bid", "Bid #GEM/2026/B/884210 (48V traction controllers, INR 1.4 Cr)", "statutory", EpistemicKind.OBSERVED_FACT, "gem", "GeM Public Tender Portal", "2026-12-24", "Active Bid #GEM/2026/B/884210 for 48V traction controllers.", False, None),
            ("claim-kav-bom", "Production Stage", "Volume BOM mass production kitting (1000-unit Q2 schedule)", "technical", EpistemicKind.OBSERVED_FACT, "hubspot", "HubSpot Expansion Log", "2026-12-23", "1000-unit Q2 traction drive kitting schedule confirmed.", False, None),
            ("claim-kav-erp", "FY26 Invoiced Spend", "INR 62.0 Lakhs invoiced cleanly with zero overdue balances", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-26", "INR 62.0 Lakhs invoiced to Hosur TN-33 unit.", False, None),
            ("claim-kav-sig", "Expansion Readiness", "High likelihood of multi-year kitting contract post GeM award", "signal", EpistemicKind.AI_INFERENCE, "internal_llm", "Expansion Readiness Model", "2026-12-26", "Volume ramp + Neha Gokhale hire increases multi-year kitting odds.", False, None),
        ],
        timeline_spec=[
            ("2024-04-01", "Commercial", "FY24 pilot traction kit contract", "INR 41.0L initial powertrain supply contract.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24-25 rate card (INR 41.0L).", "2026-03-31"),
            ("2025-08-01", "Commercial", "Hosur dyno cell 2 commissioned", "Added automated thermal & torque load bench.", EpistemicKind.OBSERVED_FACT, "hubspot", "Dyno cell installation notes.", None),
            ("2025-10-16", "Stewardship", "Dr. Neha Gokhale joined as VP Autonomy", "Warm intro path activated from Bajaj Engineering Holdings.", EpistemicKind.OBSERVED_FACT, "hubspot", "Champion role transfer confirmed.", None),
            ("2026-12-10", "Commercial", "CFO signed FY26 rate card", "Agreed INR 62L commitment with 90-day buffer stock.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Signed FY26 addendum.", None),
            ("2026-12-24", "Statutory", "GeM Bid #884210 discovered", "Public tender for 48V traction controllers published.", EpistemicKind.OBSERVED_FACT, "gem", "GeM tender XML scrape.", None),
        ],
        bom_spec=[
            ("INF-IM48-100", "48V Traction Inverter Core", 1000, "ACTIVE", None),
            ("NXP-S32K344", "Automotive Safety MCU", 1000, "ACTIVE", None),
        ],
        tender_spec=[("GEM/2026/B/884210", "GeM", "48V Traction Controllers", 140.0, "active", "2026-12-24")],
        ticket_spec=[],
        deal_spec=[("GeM #884210 1000-Unit Kitting", "proposal", 140.0, "2027-01-31", "2026-12-24")],
        comm_spec=[("email", "outbound", "GeM #884210 Pricing Draft", "Prepared buffer-stock pricing sheet awaiting rep approval.", "2026-12-24T16:10:00Z")],
        draft_subject="Q1 48V Motor Controller Volume Pricing (GeM #884210)",
        draft_body="Sharing GeM-aligned 1000-unit pricing schedule and lead-time guarantees.",
    )

    kbt = _build_rich_account(
        acc_id="kavach-battery-thermal",
        name="Kavach Battery Thermal Systems Pvt. Ltd.",
        industry="EV Thermal Management",
        region="Bengaluru, Karnataka (KA-BLR)",
        owner="Ananya Iyer",
        arr=22.4,
        old_arr=14.0,
        territory="KA-BLR",
        group_name="Kavach Mobility Group",
        legal_entity="Kavach Battery Thermal Systems Pvt. Ltd.",
        pan="AADCK7193N",
        cin="U31909KA2022PTC161004",
        gstin="29AADCK7193N1Z8",
        site_name="Bommasandra Cooling Pack Lab",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-22"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-20"),
        ],
        nodes_spec=[
            _node_spec("kbt-legal", "Kavach Battery Thermal Systems", HierarchyTier.LEGAL_ENTITY, 0, "focal", "KA-BLR", "probe42", "MCA CIN U31909KA2022PTC161004", "Sister subsidiary building liquid-cooled battery cold plates.", statutory_id="AADCK7193N", state_code="29"),
            _node_spec("kbt-gst", "Bommasandra KA-29 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "KA-BLR", "gstn", "GSTN 29AADCK7193N1Z8", "Active Karnataka tax unit for thermal manifold exports.", statutory_id="29AADCK7193N1Z8", state_code="29"),
            _node_spec("kbt-site", "Bommasandra Cooling Pack Lab", HierarchyTier.SITE_OR_LAB, 2, "site", "KA-BLR", "hubspot", "Thermal Test Bench Audit", "Glycol chiller & cell thermal runaway validation lab.", state_code="29"),
        ],
        edges_spec=[
            ("kbt-legal", "kbt-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Primary GSTIN linked to PAN AADCK7193N."),
            ("kbt-gst", "kbt-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Lab hardware billed to Bommasandra facility."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-kbt-1", "Shreya Deshpande", "Head of Thermal Architecture", "Engineering", "s.deshpande@kavachthermal.in", "2026-12-14", "DPDP Sec 3(c)(ii) B2B Legitimate", "Evaluating NTC thermistor sensor arrays.", is_champion=True),
            _stk_spec("stk-kbt-2", "Manoj Kumar", "Plant Quality Lead", "Operations", "m.kumar@kavachthermal.in", "2026-06-20", "DPDP Notice v2.1 (en)", "Stale contact (>90d); re-verify before Q1 review.", stale=True),
            _stk_spec("stk-kbt-3", "Divya Menon", "Accounts Payable Manager", "Finance", "d.menon@kavachthermal.in", "2026-11-28", "DPDP Sec 3(c)(ii) B2B Legitimate", "Confirmed PO clearing under Net 45."),
        ],
        claims_spec=[
            ("claim-kbt-1", "Sensor Qualification", "NTC thermistor pack under thermal-shock cycling", "technical", EpistemicKind.OBSERVED_FACT, "hubspot", "Lab Test Log", "2026-12-14", "1000-cycle shock test progressing on cold plate v3.", False, None),
            ("claim-kbt-2", "FY26 Spend", "INR 22.4 Lakhs liquid cooling sensor kits", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-22", "INR 22.4L billed cleanly across FY26.", False, None),
        ],
        timeline_spec=[
            ("2024-06-01", "Commercial", "Seed thermal test kit order", "Initial INR 14.0L order for prototype rigs.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24 prototype contract.", "2025-12-31"),
            ("2025-09-12", "Statutory", "ISO-26262 safety prep kicked off", "Compliance review for EV pack controller sensors.", EpistemicKind.OBSERVED_FACT, "probe42", "Consultant engagement recorded.", None),
            ("2026-04-02", "Commercial", "FY26 cooling kit MSA active", "Upgraded to INR 22.4L annual schedule.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Active contract verified.", None),
            ("2026-12-14", "Commercial", "Thermal-shock cycling milestone", "Passed 600/1000 cycles with zero drift.", EpistemicKind.OBSERVED_FACT, "hubspot", "FAE summary emailed.", None),
        ],
        bom_spec=[("TI-TMP117", "High-Accuracy Thermal Sensor", 400, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("Cold-Plate Sensor Pack FY27", "qualification", 18.0, "2027-04-15", "2026-11-05")],
        comm_spec=[("call", "inbound", "NTC Array Lead-Time Inquiry", "Shreya asked for MOQ on reel packaging.", "2026-12-14T10:30:00Z")],
        draft_subject="Thermistor array MOQ & reel lead times",
        draft_body="Sharing Q1 Bommasandra delivery lead times.",
    )

    # Conglomerate 3: Vardhman Industrial & Logistics Group (4 accounts — keeps legacy 26, contested webmail, P2 fire, SuryaPulse!)
    vrd = _build_rich_account(
        acc_id="vardhman-drives-controls",
        name="Vardhman Drives & Controls LLP",
        industry="Drives & Control Panels",
        region="Ludhiana, Punjab (PB-03)",
        owner="Ananya Iyer",
        arr=18.4,
        old_arr=12.2,
        territory="PB-03",
        group_name="Vardhman Industrial & Logistics Group",
        legal_entity="Vardhman Drives & Controls LLP",
        pan="AABFV3318D",
        gstin="03AABFV3318D1Z5",
        site_name="Focal Point Phase V Works",
        resolution_version=3,
        contested=ContestedClusterInfo(
            is_contested=True,
            reason="Shared generic webmail hub (sales.india@gmail.com) triggered false rollup warning across HubSpot & Zoho CRM.",
            resolution_version=3,
        ),
        coverage=[
            CoverageCheck(source="GSTN Portal", state=CheckCoverageState.VERIFIED, checked_at="2026-12-19"),
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.NOT_CHECKED),
        ],
        nodes_spec=[
            _node_spec("vrd-grp", "Vardhman Industrial & Logistics Group", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "PB-03", "zoho_crm", "Group Attribution (Unverified)", "Industrial conglomerate hub uniting drives, smart-grid, tooling & solar units.", contested=True),
            _node_spec("vrd-legal", "Vardhman Drives & Controls LLP", HierarchyTier.LEGAL_ENTITY, 0, "focal", "PB-03", "gstn", "GSTN LLP Verification", "Active LLP registration in Ludhiana; awaiting manual ER check.", statutory_id="AABFV3318D", state_code="03", contested=True),
            _node_spec("vrd-gst-03", "Ludhiana PB-03 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "PB-03", "gstn", "GSTN 03AABFV3318D1Z5", "Punjab tax registration verified active.", statutory_id="03AABFV3318D1Z5", state_code="03"),
            _node_spec("vrd-hub", "gmail.com Hub (Isolated)", HierarchyTier.SITE_OR_LAB, 1, "non_identifying_hub", "PB-03", "zoho_crm", "Zoho Supernode Guard Alert", "Shared webmail sales.india@gmail.com appears across 14 unrelated SME records — quarantined.", contested=True),
        ],
        edges_spec=[
            ("vrd-grp", "vrd-legal", "owns", EpistemicKind.AI_INFERENCE, "ownership", "2024-06-01", "Unverified rollup awaiting stewardship review."),
            ("vrd-legal", "vrd-gst-03", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Punjab GSTIN matched to LLP PAN."),
            ("vrd-legal", "vrd-hub", "shared_email_blocked", EpistemicKind.OBSERVED_FACT, "quarantine", "2026-12-16", "Supernode guard quarantined generic gmail.com link."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-vrd-1", "Harpreet Singh", "Managing Partner", "Operations", "sales.india@gmail.com", "2026-08-05", "DPDP Review Pending", "Generic shared email; flagged stale >90d.", stale=True, is_blocker=True, connector="zoho_crm"),
            _stk_spec("stk-vrd-2", "Gurpreet Kaur", "Panel Engineering Lead", "Engineering", "g.kaur@vardhmandrives.in", "2026-12-04", "DPDP Sec 3(c)(ii) B2B Legitimate", "Verified corporate domain contact added Dec 2026."),
            _stk_spec("stk-vrd-3", "Rakesh Gupta", "Accounts Officer", "Finance", "accounts@vardhmandrives.in", "2026-10-12", "DPDP Notice v2.1 (en)", "Confirmed LLP PAN for credit KYC."),
        ],
        claims_spec=[
            ("claim-vrd-1", "GST Registration", "Active LLP GSTIN 03AABFV3318D1Z5 (Punjab)", "statutory", EpistemicKind.OBSERVED_FACT, "gstn", "GSTN Verification Check", "2026-12-19", "Active LLP GSTIN 03AABFV3318D1Z5 verified.", False, None),
            ("claim-vrd-2", "Estimated Annual Potential", "INR 18.4 Lakhs (rollup unverified until ER resolves)", "commercial", EpistemicKind.AI_INFERENCE, "zoho_crm", "Zoho CRM Estimate", "2026-12-16", "Potential estimate contested due to generic webmail match.", False, ProvenanceConflict(source_label="HubSpot CRM", value="INR 26.8 Lakhs", ingested_at="2026-12-16T09:00:00Z", excerpt="Merged unrelated Jalandhar SME quotes.")),
        ],
        timeline_spec=[
            ("2024-04-10", "Commercial", "Legacy distributor account created", "Historical INR 12.2L baseline entered in Zoho.", EpistemicKind.OBSERVED_FACT, "zoho_crm", "Superseded pre-cleanup record.", "2025-12-31"),
            ("2025-07-22", "Statutory", "LLP GSTIN re-verified", "PAN AABFV3318D active with zero defaults.", EpistemicKind.OBSERVED_FACT, "gstn", "Routine GSTN batch check.", None),
            ("2026-10-12", "Stewardship", "Corporate domain email captured", "g.kaur@vardhmandrives.in added alongside webmail.", EpistemicKind.OBSERVED_FACT, "hubspot", "Domain verification note.", None),
            ("2026-12-16", "Stewardship", "Cluster quarantined for review", "Supernode guard blocked auto-merge on sales.india@gmail.com.", EpistemicKind.OBSERVED_FACT, "zoho_crm", "Quarantine trigger pm-2.", None),
        ],
        bom_spec=[("SCH-ATV320", "Variable Frequency Drive Module", 40, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("Control Panel Retrofit Batch", "discovery", 9.2, "2027-03-31", "2026-12-04")],
        comm_spec=[("email", "inbound", "KYC PAN Confirmation", "Rakesh attached signed LLP certificate.", "2026-10-12T13:20:00Z")],
        draft_subject="Account verification before quote release",
        draft_body="Held pending RevOps entity resolution review.",
    )

    ind = _build_rich_account(
        acc_id="indus-grid-telematics",
        name="Indus Grid Telematics Solutions",
        industry="Smart Grid & Industrial IoT",
        region="New Delhi, NCR (DL-NCR)",
        owner="Meera Nair",
        arr=38.0,
        old_arr=27.5,
        territory="DL-NCR",
        group_name="Vardhman Industrial & Logistics Group",
        legal_entity="Indus Grid Telematics Solutions Pvt. Ltd.",
        pan="AADCI9012M",
        cin="U72900DL2019PTC352110",
        gstin="07AADCI9012M1ZE",
        site_name="Okhla Industrial Estate Phase III",
        active_fire=ActiveFireInfo(
            has_fire=True,
            ticket_id="ZENDESK-9012",
            severity="P2",
            summary="P2 Firmware OTA regression affecting 18 substation RTUs in North Delhi feeder ring.",
        ),
        coverage=[
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            CoverageCheck(source="Tofler MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-10"),
        ],
        nodes_spec=[
            _node_spec("ind-legal", "Indus Grid Telematics Solutions", HierarchyTier.LEGAL_ENTITY, 0, "focal", "DL-NCR", "tofler", "Tofler CIN U72900DL2019PTC352110", "Smart grid RTU vendor; board roster DIR-12 conflict flagged vs Probe42.", statutory_id="AADCI9012M", state_code="07", active_fire=True, conflict_with=ProvenanceConflict(source_label="Probe42 MCA", value="4 active directors", ingested_at="2026-12-23T14:00:00Z", excerpt="New independent director appointed Nov 2026.")),
            _node_spec("ind-gst-dl", "Delhi DL-07 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "DL-NCR", "gstn", "GSTN 07AADCI9012M1ZE", "Delhi state GSTIN handling North Delhi substation billing.", statutory_id="07AADCI9012M1ZE", state_code="07"),
            _node_spec("ind-site", "Okhla Phase III Facility", HierarchyTier.SITE_OR_LAB, 2, "site", "DL-NCR", "gem", "Okhla Manufacturing Inspection", "IP65 enclosure assembly & RTU burn-in lab.", state_code="07"),
            _node_spec("ind-site-sub", "Rohini Feeder Ring NOC", HierarchyTier.SITE_OR_LAB, 2, "site", "DL-NCR", "zendesk", "ZENDESK-9012 Telemetry Dump", "Impacted monitoring site running OTA rollback firmware.", state_code="07", active_fire=True),
        ],
        edges_spec=[
            ("ind-legal", "ind-gst-dl", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Delhi GSTIN linked to PAN."),
            ("ind-gst-dl", "ind-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Assembly invoices mapped to Okhla Phase III."),
            ("ind-gst-dl", "ind-site-sub", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-11-01", "NOC telemetry support contract."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-ind-1", "Arjun Malhotra", "Director of Grid Operations", "Operations", "ops@indusgrid.in", "2026-12-20", "DPDP Notice v2.1 (hi)", "Leading North Delhi RTU rollback verification."),
            _stk_spec("stk-ind-2", "Sneha Verma", "Procurement Lead", "Procurement", "s.verma@indusgrid.in", "2026-07-15", "DPDP Sec 3(c)(ii) B2B Legitimate", "Stale procurement verification (>90d).", stale=True),
            _stk_spec("stk-ind-3", "Nikhil Kapoor", "Firmware Engineering Lead", "Engineering", "n.kapoor@indusgrid.in", "2026-12-26", "DPDP Sec 3(c)(ii) B2B Legitimate", "Direct engineer on P2 ZENDESK-9012.", connector="zendesk"),
        ],
        claims_spec=[
            ("claim-ind-gem", "Active GeM Bid", "Bid #GEM/2026/B/901455 (Smart Grid RTU deployment)", "statutory", EpistemicKind.OBSERVED_FACT, "gem", "GeM Public Tender Portal", "2026-12-24", "Smart Grid IoT RTU Bid #GEM/2026/B/901455 open through Jan 2027.", False, None),
            ("claim-ind-dir", "Board Composition", "Tofler: 3 directors vs Probe42: 4 directors (DIR-12 lag)", "statutory", EpistemicKind.OBSERVED_FACT, "tofler", "Tofler Director Roster", "2026-12-23", "3 active directors listed on Tofler; Probe42 reflects DIR-12 appointment.", False, ProvenanceConflict(source_label="Probe42 MCA", value="4 active directors", ingested_at="2026-12-23T14:00:00Z", excerpt="Independent director added Nov 2026.")),
        ],
        timeline_spec=[
            ("2024-03-15", "Commercial", "FY24 RTU pilot deployed", "INR 27.5L pilot across 6 feeders.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded pilot contract.", "2025-12-31"),
            ("2025-11-01", "Commercial", "Rohini NOC expansion", "Added 18 substation monitoring endpoints.", EpistemicKind.OBSERVED_FACT, "hubspot", "NOC expansion PO.", None),
            ("2026-12-24", "Statutory", "GeM Smart Grid RTU bid tracked", "Bid #GEM/2026/B/901455 open through Jan 2027.", EpistemicKind.OBSERVED_FACT, "gem", "GeM XML record.", None),
            ("2026-12-26", "Support", "P2 ZENDESK-9012 opened", "OTA rollback issued for 18 North Delhi RTU nodes.", EpistemicKind.OBSERVED_FACT, "zendesk", "P2 alert escalated by Arjun.", None),
        ],
        bom_spec=[("QUECTEL-EC200U", "4G LTE Telemetry Modem", 180, "ACTIVE", None)],
        tender_spec=[("GEM/2026/B/901455", "GeM", "Smart Grid IoT RTUs", 95.0, "active", "2026-12-24")],
        ticket_spec=[("ZENDESK-9012", "P2", "open", "OTA firmware regression affecting 18 North Delhi RTUs.", "2026-12-26", None)],
        deal_spec=[("North Delhi Ring Phase II", "proposal", 48.0, "2027-02-28", "2026-11-18")],
        comm_spec=[("email", "inbound", "OTA Patch Request", "Arjun asked for rollback checksum before reopening tender talk.", "2026-12-26T17:00:00Z")],
        draft_subject="OTA patch verification before GeM expansion talk",
        draft_body="Waiting for P2 ZENDESK-9012 closure sign-off.",
    )

    dam = _build_rich_account(
        acc_id="daman-precision-stamping",
        name="Daman Precision Stamping & Tooling",
        industry="Precision Tooling & Enclosures",
        region="Daman, Dadra & Nagar Haveli (DD-26)",
        owner="Rohan Deshmukh",
        arr=24.6,
        old_arr=16.8,
        territory="DD-26",
        group_name="Vardhman Industrial & Logistics Group",
        legal_entity="Daman Precision Stamping Pvt. Ltd.",
        pan="AABCD5541Q",
        gstin="26AABCD5541Q1Z3",
        site_name="Somnath Industrial Estate Unit 2",
        coverage=[
            CoverageCheck(source="GSTN Portal", state=CheckCoverageState.VERIFIED, checked_at="2026-12-21"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.NOT_CHECKED),
        ],
        nodes_spec=[
            _node_spec("dam-legal", "Daman Precision Stamping Pvt. Ltd.", HierarchyTier.LEGAL_ENTITY, 0, "focal", "DD-26", "gstn", "GSTN Legacy PAN Profile", "Stamped aluminum chassis supplier operating across Daman & Vapi.", statutory_id="AABCD5541Q", state_code="26"),
            _node_spec("dam-gst-26", "Daman DD-26 Tax Unit (Legacy Code)", HierarchyTier.TAX_UNIT, 1, "tax_unit", "DD-26", "gstn", "GSTN Legacy State Code 26", "Legacy UT code 26 warning: verify migration against 26/38 DNH-DD mapping.", statutory_id="26AABCD5541Q1Z3", state_code="26"),
            _node_spec("dam-gst-24", "Vapi GJ-24 Depot", HierarchyTier.TAX_UNIT, 1, "tax_unit", "GJ-24", "tally_prime", "Vapi Dispatch Ledger GJ-24", "Cross-border Gujarat GSTIN handling western freight shipments.", statutory_id="24AABCD5541Q1Z7", state_code="24"),
            _node_spec("dam-site-1", "Somnath Estate Unit 2", HierarchyTier.SITE_OR_LAB, 2, "site", "DD-26", "hubspot", "Plant Site Inspection", "CNC stamping press facility in Daman.", state_code="26"),
            _node_spec("dam-site-2", "Western Freight Cold-Chain Depot", HierarchyTier.SITE_OR_LAB, 2, "site", "GJ-24", "hubspot", "Logistics Yard Registration", "Cold-chain enclosure staging warehouse near Vapi NH-48.", state_code="24", valid_from="2025-05-01"),
        ],
        edges_spec=[
            ("dam-legal", "dam-gst-26", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Legacy state code 26 GSTIN attached."),
            ("dam-legal", "dam-gst-24", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Gujarat Vapi GSTIN shares PAN AABCD5541Q."),
            ("dam-gst-26", "dam-site-1", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Unit 2 stamping plant billed under DD-26."),
            ("dam-gst-24", "dam-site-2", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-05-01", "Vapi depot billed under GJ-24."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-dam-1", "Nitin Patel", "Head of Procurement", "Procurement", "n.patel@damanstamping.in", "2026-12-11", "DPDP Notice v2.1 (en)", "Verified dispatch GSTIN inquiry contact."),
            _stk_spec("stk-dam-2", "Bhavin Desai", "Tooling Operations Manager", "Operations", "b.desai@damanstamping.in", "2026-11-15", "DPDP Sec 3(c)(ii) B2B Legitimate", "Oversees press tooling tolerances at Unit 2."),
            _stk_spec("stk-dam-3", "Seema Joshi", "Tax & Compliance Advisor", "Finance", "s.joshi@damanstamping.in", "2026-06-05", "DPDP Notice v2.1 (en)", "Stale tax verification (>90d); reconfirm state code 26.", stale=True),
        ],
        claims_spec=[
            ("claim-dam-1", "Legacy GSTIN State Code 26", "26AABCD5541Q1Z3 (Legacy UT code 26/38 mapping review)", "statutory", EpistemicKind.OBSERVED_FACT, "gstn", "GSTN Legacy Validator", "2026-12-21", "State code 26 detected on Daman registration.", False, None),
            ("claim-dam-2", "FY26 Supply Spend", "INR 24.6 Lakhs stamped aluminum chassis contracts", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-20", "INR 24.6L billed across DD-26 and GJ-24 units.", False, None),
        ],
        timeline_spec=[
            ("2024-04-01", "Commercial", "FY24 chassis tooling agreement", "INR 16.8L initial press-line supply contract.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24 supply schedule.", "2026-03-31"),
            ("2025-05-01", "Commercial", "Vapi Cold-Chain depot opened", "Expanded regional staging hub on NH-48.", EpistemicKind.OBSERVED_FACT, "hubspot", "Warehouse lease confirmed.", None),
            ("2026-04-05", "Commercial", "FY26 chassis rate card renewed", "Stepped up to INR 24.6L.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Active FY26 agreement.", None),
            ("2026-12-21", "Statutory", "State code 26 migration advisory raised", "Manual tax check flagged against merged UT state code 26/38.", EpistemicKind.OBSERVED_FACT, "gstn", "Validator rule EC-2.", None),
        ],
        bom_spec=[("ALU-6061-CHS", "Stamped Chassis Enclosure", 600, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("NH-48 Cold-Chain Rack Enclosures", "qualification", 16.0, "2027-03-20", "2026-11-10")],
        comm_spec=[("email", "outbound", "State Code 26 Dispatch Confirmation", "Asked Nitin to confirm billing GSTIN for Q1 POs.", "2026-12-21T10:00:00Z")],
        draft_subject="Verify Vapi vs Daman dispatch GSTIN",
        draft_body="Confirming whether Q1 chassis POs bill under 26 or 24 GSTIN.",
    )

    sp = _build_rich_account(
        acc_id="gujarat-solar-microgrids",
        name="SuryaPulse Microgrids Pvt. Ltd.",
        industry="Solar Inverters & Grid Storage",
        region="Ahmedabad, Gujarat (GJ-24)",
        owner="Karthik Reddy",
        arr=54.2,
        old_arr=38.0,
        territory="GJ-24",
        group_name="Vardhman Industrial & Logistics Group",
        legal_entity="SuryaPulse Microgrids Pvt. Ltd.",
        pan="AADCS8123R",
        cin="U40106GJ2020PTC115430",
        gstin="24AADCS8123R1Z9",
        site_name="Sanand Renewable Tech Park",
        resolution_version=3,
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-27"),
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-25"),
        ],
        nodes_spec=[
            _node_spec("sp-legal", "SuryaPulse Microgrids Pvt. Ltd.", HierarchyTier.LEGAL_ENTITY, 0, "focal", "GJ-24", "probe42", "MCA CIN U40106GJ2020PTC115430", "Solar MPPT inverter manufacturer post-merge pm-4.", statutory_id="AADCS8123R", state_code="24"),
            _node_spec("sp-gst-gj", "Sanand GJ-24 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "GJ-24", "gstn", "GSTN 24AADCS8123R1Z9", "Clean active Gujarat GSTIN billing INR 54.2L FY26.", statutory_id="24AADCS8123R1Z9", state_code="24"),
            _node_spec("sp-site", "Sanand Renewable Tech Park", HierarchyTier.SITE_OR_LAB, 2, "site", "GJ-24", "tally_prime", "Sanand Plant Dispatch", "Main inverter assembly and MPPT power testing floor.", state_code="24"),
            _node_spec("sp-site-hyd", "Hyderabad Service Depot (Planned)", HierarchyTier.SITE_OR_LAB, 2, "site", "TS-36", "internal_llm", "Expansion Signal Inference", "Planned TS-36 depot inferred from GeM bid & hiring postings.", state_code="36", epistemic=EpistemicKind.AI_INFERENCE, valid_from="2026-10-01"),
        ],
        edges_spec=[
            ("sp-legal", "sp-gst-gj", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Primary Gujarat GSTIN linked."),
            ("sp-gst-gj", "sp-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Sanand plant billed under GJ-24."),
            ("sp-legal", "sp-site-hyd", "plans_expansion", EpistemicKind.AI_INFERENCE, "expansion", "2026-10-01", "Inferred expansion depot for Telangana microgrid rollout."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-sp-1", "Mehul Shah", "VP Engineering", "Engineering", "m.shah@suryapulse.in", "2026-12-23", "DPDP Sec 3(c)(ii) B2B Legitimate", "Leading TI-TPS54331 NRND migration review.", is_champion=True),
            _stk_spec("stk-sp-2", "Anjali Mehta", "Commercial Finance Lead", "Finance", "a.mehta@suryapulse.in", "2026-12-19", "DPDP Sec 3(c)(ii) B2B Legitimate", "Signed off zero-overdue FY26 ledger."),
            _stk_spec("stk-sp-3", "Pranav Trivedi", "Procurement Manager", "Procurement", "p.trivedi@suryapulse.in", "2026-12-08", "DPDP Sec 3(c)(ii) B2B Legitimate", "Managing GeM #912880 component POs."),
        ],
        claims_spec=[
            ("claim-sp-1", "FY26 Invoiced Revenue", "INR 54.2 Lakhs inverter MPPT power modules", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-27", "INR 54.2L invoiced with 0 overdue balances.", False, None),
            ("claim-sp-2", "DFM Pilot Stage", "TI-LM2596 -> TI-TPS54331 regulator migration", "technical", EpistemicKind.OBSERVED_FACT, "hubspot", "Sanand DFM Log", "2026-12-23", "Migration schematic shared for DFM lock.", False, None),
            ("claim-sp-3", "Active GeM Bid", "Bid #GEM/2026/B/912880 (rural solar microgrid inverters)", "statutory", EpistemicKind.OBSERVED_FACT, "gem", "GeM Public Tender Portal", "2026-12-25", "Rural microgrid tender open.", False, None),
        ],
        timeline_spec=[
            ("2024-04-01", "Commercial", "FY24 solar inverter supply baseline", "INR 38.0L MPPT power module agreement.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24 agreement.", "2026-03-31"),
            ("2025-11-12", "Statutory", "MNRE quality certification renewed", "Sanand facility passed inverter efficiency audit.", EpistemicKind.OBSERVED_FACT, "probe42", "Certificate logged.", None),
            ("2026-12-23", "Stewardship", "Duplicate entity merged (pm-4)", "Merged 'SuryaPulse Energy Gujarat' with recoverable snapshot.", EpistemicKind.OBSERVED_FACT, "zoho_crm", "Snapshot stored in ckg_match_snapshots.", None),
            ("2026-12-25", "Statutory", "GeM Microgrid Bid logged", "Bid #GEM/2026/B/912880 opened.", EpistemicKind.OBSERVED_FACT, "gem", "GeM tender record.", None),
        ],
        bom_spec=[
            ("TI-LM2596", "Step-Down Regulator", 1200, "NRND", "TI-TPS54331"),
            ("TI-TPS54331", "Pin-Compatible Replacement", 1200, "ACTIVE", None),
        ],
        tender_spec=[("GEM/2026/B/912880", "GeM", "Rural Solar Microgrid Inverters", 112.0, "active", "2026-12-25")],
        ticket_spec=[],
        deal_spec=[("TPS54331 Volume Migration", "negotiation", 32.0, "2027-02-10", "2026-12-01")],
        comm_spec=[("email", "outbound", "TI-TPS54331 DFM Pack", "Reference schematic sent ahead of GeM #912880.", "2026-12-23T14:00:00Z")],
        draft_subject="TI-TPS54331 NRND migration kit for Sanand DFM",
        draft_body="Attaching reference schematic and GeM delivery lead times.",
    )

    # Conglomerate 4: Deccan Life Sciences Group (2 accounts)
    dec = _build_rich_account(
        acc_id="deccan-medtech-devices",
        name="Deccan MedTech Diagnostics Pvt. Ltd.",
        industry="Medical Electronics & Diagnostics",
        region="Hyderabad, Telangana (TS-36)",
        owner="Karthik Reddy",
        arr=41.5,
        old_arr=29.0,
        territory="TS-36",
        group_name="Deccan Life Sciences Group",
        legal_entity="Deccan MedTech Diagnostics Pvt. Ltd.",
        pan="AABCD6677N",
        cin="U33100TG2019PTC131220",
        gstin="36AABCD6677N1Z1",
        site_name="Genome Valley R&D Facility",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-22"),
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-21"),
        ],
        nodes_spec=[
            _node_spec("dec-grp", "Deccan Life Sciences Group", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "TS-36", "probe42", "MCA Healthcare Group Registry", "Parent life-sciences group owning Hyderabad MedTech & Pune Diagnostics."),
            _node_spec("dec-legal", "Deccan MedTech Diagnostics", HierarchyTier.LEGAL_ENTITY, 0, "focal", "TS-36", "probe42", "MCA CIN U33100TG2019PTC131220", "ISO-13485 certified medical analyzer manufacturer.", statutory_id="AABCD6677N", state_code="36"),
            _node_spec("dec-gst-ts", "Hyderabad TS-36 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "TS-36", "gstn", "GSTN 36AABCD6677N1Z1", "Active Telangana GSTIN billing INR 41.5L (vs CRM INR 58.0L conflict).", statutory_id="36AABCD6677N1Z1", state_code="36", conflict_with=ProvenanceConflict(source_label="HubSpot CRM", value="INR 58.0 Lakhs", ingested_at="2026-12-12T10:00:00Z", excerpt="Unbooked Q4 pipeline accidentally entered into ARR field.")),
            _node_spec("dec-site", "Genome Valley R&D Facility", HierarchyTier.SITE_OR_LAB, 2, "site", "TS-36", "hubspot", "ISO-13485 Traceability Log", "Bedside analyzer evaluation lab with cleanroom certification.", state_code="36"),
            _node_spec("dec-sib-pun", "Deccan Clinical Diagnostics Pune", HierarchyTier.LEGAL_ENTITY, 2, "sibling_entity", "MH-27", "probe42", "Sister Entity Record", "Reagent & clinical reader sister company in Pune.", statutory_id="AABCD6678P", state_code="27"),
        ],
        edges_spec=[
            ("dec-grp", "dec-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Parent ownership verified."),
            ("dec-grp", "dec-sib-pun", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Sister entity in Pune owned by group."),
            ("dec-legal", "dec-gst-ts", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Telangana GSTIN verified."),
            ("dec-gst-ts", "dec-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Genome Valley facility linked."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-dec-1", "Dr. Srinivas Rao", "VP R&D Diagnostics", "Engineering", "s.rao@deccanmedtech.in", "2026-12-20", "DPDP Notice v2.1 (te)", "Evaluating silicon lot traceability pack.", is_champion=True),
            _stk_spec("stk-dec-2", "Lakshmi Devi", "Head of QA Compliance", "Operations", "l.devi@deccanmedtech.in", "2026-06-15", "DPDP Notice v2.1 (te)", "QA lead contact stale >90d; open access grievance logged.", stale=True, is_blocker=True),
            _stk_spec("stk-dec-3", "Venkat Reddy", "Supply Chain Director", "Procurement", "v.reddy@deccanmedtech.in", "2026-11-22", "DPDP Sec 3(c)(ii) B2B Legitimate", "Requires lot traceability certificates for ISO-13485."),
        ],
        claims_spec=[
            ("claim-dec-1", "Early Design-In Stage", "Datasheet sample evaluation chip request logged for bedside analyzer", "technical", EpistemicKind.OBSERVED_FACT, "hubspot", "Genome Valley Lab Notes", "2026-12-20", "Sample eval request logged by Dr. Srinivas Rao.", False, None),
            ("claim-dec-2", "FY26 Invoiced ARR", "INR 41.5 Lakhs (corrected vs CRM INR 58.0L)", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-22", "Tally actuals INR 41.5L supersede unbooked CRM pipeline.", False, ProvenanceConflict(source_label="HubSpot CRM", value="INR 58.0 Lakhs", ingested_at="2026-12-12T10:00:00Z", excerpt="Unbooked Q4 pipeline accidentally rolled into FY26 actuals.")),
        ],
        timeline_spec=[
            ("2024-03-01", "Statutory", "ISO-13485 audit passed", "Baseline medical electronics quality certification.", EpistemicKind.OBSERVED_FACT, "probe42", "Audited ISO certificate.", "2025-12-31"),
            ("2025-08-19", "Commercial", "FY25 analyzer pilot invoiced", "INR 29.0L evaluation lot billed.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally FY25 invoice verified.", None),
            ("2026-12-12", "Stewardship", "CRM ARR conflict detected", "HubSpot showed INR 58.0L vs Tally INR 41.5L.", EpistemicKind.OBSERVED_FACT, "hubspot", "Flagged automated discrepancy.", None),
            ("2026-12-22", "Stewardship", "ARR conflict flag resolved", "RevOps verified INR 41.5L Tally actuals supersede CRM.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Resolution flag-4 closed.", None),
        ],
        bom_spec=[("ADI-AD7124", "Precision Medical ADC", 200, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("Bedside Analyzer Silicon Lot", "discovery", 21.0, "2027-04-30", "2026-12-02")],
        comm_spec=[("email", "outbound", "ISO-13485 Lot Traceability", "Sent lot cert packet to Dr. Srinivas Rao.", "2026-12-20T12:00:00Z")],
        draft_subject="Datasheet follow-up & ISO-13485 traceability pack",
        draft_body="Sharing evaluation silicon lot traceability for Genome Valley lab.",
    )

    ddp = _build_rich_account(
        acc_id="deccan-diagnostics-pune",
        name="Deccan Clinical Diagnostics Pune Pvt. Ltd.",
        industry="Clinical Diagnostic Readers",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr=19.2,
        old_arr=13.5,
        territory="MH-27",
        group_name="Deccan Life Sciences Group",
        legal_entity="Deccan Clinical Diagnostics Pune Pvt. Ltd.",
        pan="AABCD6678P",
        cin="U33100PN2021PTC201442",
        gstin="27AABCD6678P1Z4",
        site_name="Hinjewadi BioTech Park Unit 3",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-18"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-15"),
        ],
        nodes_spec=[
            _node_spec("ddp-legal", "Deccan Clinical Diagnostics Pune", HierarchyTier.LEGAL_ENTITY, 0, "focal", "MH-27", "probe42", "MCA CIN U33100PN2021PTC201442", "Clinical optical reader subsidiary under Deccan Life Sciences Group.", statutory_id="AABCD6678P", state_code="27"),
            _node_spec("ddp-gst", "Hinjewadi MH-27 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "MH-27", "gstn", "GSTN 27AABCD6678P1Z4", "Maharashtra GSTIN registered at Hinjewadi BioTech Park.", statutory_id="27AABCD6678P1Z4", state_code="27"),
            _node_spec("ddp-site", "Hinjewadi BioTech Park Unit 3", HierarchyTier.SITE_OR_LAB, 2, "site", "MH-27", "hubspot", "Cleanroom Assembly Audit", "Optical fluorescence reader calibration site.", state_code="27"),
        ],
        edges_spec=[
            ("ddp-legal", "ddp-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "MH-27 GSTIN mapped to PAN."),
            ("ddp-gst", "ddp-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Unit 3 cleanroom operations."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-ddp-1", "Dr. Aparna Kulkarni", "Director Clinical Optics", "Engineering", "a.kulkarni@deccandiag.in", "2026-12-16", "DPDP Notice v2.1 (mr)", "Cross-referencing Hyderabad ADC modules.", is_champion=True),
            _stk_spec("stk-ddp-2", "Sameer Gokhale", "Quality Assurance Head", "Operations", "s.gokhale@deccandiag.in", "2026-11-10", "DPDP Sec 3(c)(ii) B2B Legitimate", "Signed optical test rig checklist."),
            _stk_spec("stk-ddp-3", "Neha Joshi", "Procurement Lead", "Procurement", "n.joshi@deccandiag.in", "2026-10-25", "DPDP Sec 3(c)(ii) B2B Legitimate", "Handles annual reagent & PCB orders."),
        ],
        claims_spec=[
            ("claim-ddp-1", "FY26 Diagnostic Spend", "INR 19.2 Lakhs optical driver boards", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-18", "Clean FY26 billing record.", False, None),
        ],
        timeline_spec=[
            ("2024-05-20", "Commercial", "FY24 reader kit contract", "INR 13.5L baseline contract.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24 agreement.", "2026-03-31"),
            ("2025-10-01", "Commercial", "Unit 3 cleanroom expanded", "Doubled reader calibration throughput.", EpistemicKind.OBSERVED_FACT, "hubspot", "Expansion update logged.", None),
            ("2026-04-10", "Commercial", "FY26 supply renewal signed", "INR 19.2L rate card active.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Signed PO.", None),
            ("2026-12-16", "Commercial", "Joint optics spec check", "Aligned ADC BOM across Pune & Hyderabad sites.", EpistemicKind.OBSERVED_FACT, "hubspot", "Meeting summary.", None),
        ],
        bom_spec=[("OSRAM-SFH4550", "IR Optical Emitter", 500, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("Shared ADC Module Standardization", "qualification", 11.5, "2027-03-25", "2026-12-08")],
        comm_spec=[("meeting", "outbound", "Cross-Site Diagnostics Review", "Reviewed common ADC module spec with Hyderabad.", "2026-12-16T11:00:00Z")],
        draft_subject="Deccan Life Sciences unified ADC pricing",
        draft_body="Sharing joint Pune + Hyderabad volume tiers.",
    )

    # Conglomerate 5: Sahyadri Defence & Aerospace Group (2 accounts — fixes identical 15d6347a hash bug!)
    sah = _build_rich_account(
        acc_id="sahyadri-aerospace-foundry",
        name="Sahyadri Aerospace & Composites Pvt. Ltd.",
        trade_name="Sahyadri Composites Nashik",
        industry="Aerospace & Defense Robotics",
        region="Nashik, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr=76.0,
        old_arr=52.0,
        territory="MH-27",
        group_name="Sahyadri Defence & Aerospace Group",
        legal_entity="Sahyadri Aerospace & Composites Pvt. Ltd.",
        pan="AABCS4412P",
        cin="U35300MH2017PTC298711",
        gstin="27AABCS4412P1Z6",
        site_name="Ambad Aerospace Foundry",
        resolution_version=5,
        payment_terms="Net 30",
        old_payment_terms="Net 45",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-27"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
        ],
        nodes_spec=[
            _node_spec("sah-grp", "Sahyadri Defence Group", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "MH-27", "probe42", "MCA Defence Group Holding Return", "Holding group filing: Sahyadri Defence & Aerospace Group consolidates Composites (Nashik/Nagpur) and Avionics (Pune)."),
            _node_spec("sah-legal", "Sahyadri Aerospace & Composites", HierarchyTier.LEGAL_ENTITY, 0, "focal", "MH-27", "probe42", "MCA CIN U35300MH2017PTC298711", "Primary aerospace composites entity, PAN AABCS4412P, FY25 audited revenue INR 214 Cr, AS9100D certified.", statutory_id="AABCS4412P", state_code="27", direct_claim_ids=["claim-sah-1"]),
            _node_spec("sah-gst-mh", "Nashik MH-27 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "MH-27", "gstn", "GSTN 27AABCS4412P1Z6", "Verified Maharashtra GSTIN covering Ambad Foundry & Nagpur MIHAN SEZ invoicing (INR 76.0L FY26).", statutory_id="27AABCS4412P1Z6", state_code="27"),
            _node_spec("sah-site-1", "Ambad Nashik Foundry", HierarchyTier.SITE_OR_LAB, 1, "site", "MH-27", "tally_prime", "Ambad Plant Dispatch Register FY26", "Carbon-composite airframe foundry in Ambad MIDC Nashik; 42 MIL-grade harness lots shipped in FY26.", state_code="27", direct_claim_ids=["claim-sah-2"]),
            _node_spec("sah-site-2", "Nagpur MIHAN SEZ Assembly", HierarchyTier.SITE_OR_LAB, 1, "site", "MH-27", "internal_llm", "SEZ Redundancy Expansion Inference", "MIHAN SEZ line expansion indicates projected Q1 demand for dual-rail telemetry harness assemblies.", state_code="27", epistemic=EpistemicKind.AI_INFERENCE, confidence=0.81, direct_claim_ids=["claim-sah-3"]),
            _node_spec("sah-sib-av", "Sahyadri Avionics Pune", HierarchyTier.LEGAL_ENTITY, 2, "sibling_entity", "MH-27", "probe42", "Sister Subsidiary MCA Return", "Pune avionics flight-controller subsidiary sharing defence clearance under Sahyadri Defence Group.", statutory_id="AABCS4413Q", state_code="27"),
        ],
        edges_spec=[
            ("sah-grp", "sah-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Holding owns 98.4% of Sahyadri Aerospace & Composites."),
            ("sah-grp", "sah-sib-av", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Holding owns Sahyadri Avionics Pune."),
            ("sah-legal", "sah-gst-mh", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Primary GSTIN 27AABCS4412P1Z6 linked."),
            ("sah-gst-mh", "sah-site-1", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Ambad Foundry dispatches billed under MH-27 GSTIN."),
            ("sah-gst-mh", "sah-site-2", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2025-07-01", "Nagpur MIHAN SEZ line billed under MH-27 SEZ endorsement."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-sah-1", "Col. Vikramaditya Sawant (Retd.)", "Director Programs", "Operations", "v.sawant@sahyadriaero.in", "2026-12-24", "DPDP Sec 3(c)(ii) B2B Legitimate", "Executive program owner for MIHAN SEZ expansion.", is_champion=True),
            _stk_spec("stk-sah-2", "Manisha Joshi", "VP Supply Chain", "Procurement", "m.joshi@sahyadriaero.in", "2026-12-21", "DPDP Notice v2.1 (mr)", "Approved Tally Net 30 executed write-back."),
            _stk_spec("stk-sah-3", "Rajendra Kulkarni", "Chief Metallurgist", "Engineering", "r.kulkarni@sahyadriaero.in", "2026-12-10", "DPDP Sec 3(c)(ii) B2B Legitimate", "Technical approver at Ambad Nashik Foundry."),
            _stk_spec("stk-sah-4", "Anil Deshmukh", "CFO Defence Division", "Finance", "a.deshmukh@sahyadriaero.in", "2026-12-18", "DPDP Sec 3(c)(ii) B2B Legitimate", "Signed FY26 INR 76L defence contract."),
            _stk_spec("stk-sah-5", "Priyanka Nair", "SEZ Compliance Lead", "Operations", "p.nair@sahyadriaero.in", "2026-11-29", "DPDP Notice v2.1 (en)", "Manages Nagpur SEZ customs endorsement docs."),
        ],
        claims_spec=[
            ("claim-sah-1", "FY26 Contract Value", "INR 76.0 Lakhs across Nashik Foundry + Nagpur MIHAN SEZ", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-27", "INR 76.0 Lakhs invoiced across Nashik & Nagpur SEZ.", False, None),
            ("claim-sah-2", "Qualification Stage", "Volume BOM MIL-grade harness kitting qualified", "technical", EpistemicKind.OBSERVED_FACT, "zendesk", "AS9100D Quality Log", "2026-12-19", "42 MIL-grade harness lots passed Ambad Foundry inspection.", False, None),
            ("claim-sah-3", "SEZ Redundancy Expansion", "Projected dual-rail telemetry harness demand in Q1", "signal", EpistemicKind.AI_INFERENCE, "internal_llm", "Account Readiness Inference", "2026-12-26", "SEZ defense assembly expansion suggests dual-rail connector demand.", False, None),
        ],
        timeline_spec=[
            ("2024-02-14", "Commercial", "FY24 Nashik harness baseline", "INR 52.0L MIL-grade harness agreement (Net 45).", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24-25 baseline.", "2026-03-31"),
            ("2025-07-01", "Commercial", "Nagpur MIHAN SEZ assembly opened", "Commissioned second defence assembly facility.", EpistemicKind.OBSERVED_FACT, "probe42", "SEZ inauguration notice.", None),
            ("2026-04-08", "Commercial", "FY26 contract escalated to INR 76.0L", "Added MIHAN SEZ volume harness schedule.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Active FY26 agreement.", None),
            ("2026-12-19", "Statutory", "AS9100D annual surveillance passed", "Zero major non-conformities across 42 lots.", EpistemicKind.OBSERVED_FACT, "probe42", "Audit certificate logged.", None),
            ("2026-12-27", "Commercial", "Tally payment terms write-back executed", "Synced verified Net 30 schedule to Tally Prime (replay mode).", EpistemicKind.OBSERVED_FACT, "tally_prime", "Write-back plan wb-executed completed.", None),
        ],
        bom_spec=[
            ("MIL-DTL-38999", "Circular Aero Connector", 800, "ACTIVE", None),
            ("TE-RAYCHEM-55", "High-Temp Aero Wire Harness", 1200, "ACTIVE", None),
        ],
        tender_spec=[("DEF-2026-MIHAN-12", "GeM", "Dual-Rail Telemetry Harnesses", 220.0, "awarded", "2026-10-18")],
        ticket_spec=[],
        deal_spec=[("MIHAN SEZ Dual-Rail Harness Q1", "negotiation", 58.0, "2027-01-25", "2026-11-01")],
        comm_spec=[("meeting", "outbound", "MIHAN SEZ Executive Review", "Confirmed Q1 reserved inventory with Col. Sawant.", "2026-12-24T10:00:00Z")],
        draft_subject="Nagpur SEZ dual-rail harness review",
        draft_body="Sharing Q1 MIL-grade connector lead-time table.",
    )

    sap = _build_rich_account(
        acc_id="sahyadri-avionics-pune",
        name="Sahyadri Avionics Pune Pvt. Ltd.",
        industry="Flight Controllers & Avionics",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr=33.5,
        old_arr=21.0,
        territory="MH-27",
        group_name="Sahyadri Defence & Aerospace Group",
        legal_entity="Sahyadri Avionics Pune Pvt. Ltd.",
        pan="AABCS4413Q",
        cin="U35300PN2020PTC194022",
        gstin="27AABCS4413Q1Z1",
        site_name="Talegaon Avionics Integration Lab",
        coverage=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            CoverageCheck(source="Probe42 MCA", state=CheckCoverageState.VERIFIED, checked_at="2026-12-22"),
        ],
        nodes_spec=[
            _node_spec("sap-legal", "Sahyadri Avionics Pune", HierarchyTier.LEGAL_ENTITY, 0, "focal", "MH-27", "probe42", "MCA CIN U35300PN2020PTC194022", "Flight-controller subsidiary under Sahyadri Defence Group.", statutory_id="AABCS4413Q", state_code="27"),
            _node_spec("sap-gst", "Talegaon MH-27 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "MH-27", "gstn", "GSTN 27AABCS4413Q1Z1", "Maharashtra GSTIN registered at Talegaon MIDC.", statutory_id="27AABCS4413Q1Z1", state_code="27"),
            _node_spec("sap-site", "Talegaon Avionics Lab", HierarchyTier.SITE_OR_LAB, 2, "site", "MH-27", "hubspot", "DO-178C Lab Assessment", "Flight-controller hardware-in-the-loop verification bay.", state_code="27"),
        ],
        edges_spec=[
            ("sap-legal", "sap-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "MH-27 GSTIN mapped to PAN."),
            ("sap-gst", "sap-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Avionics lab procurement billed here."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-sap-1", "Wg. Cdr. Rajesh Menon (Retd.)", "VP Avionics Engineering", "Engineering", "r.menon@sahyadriavionics.in", "2026-12-19", "DPDP Sec 3(c)(ii) B2B Legitimate", "Owns DO-254 flight controller qualification.", is_champion=True),
            _stk_spec("stk-sap-2", "Sonali Patwardhan", "Sourcing Manager", "Procurement", "s.patwardhan@sahyadriavionics.in", "2026-12-12", "DPDP Notice v2.1 (mr)", "Coordinates MIL connector orders with Nashik."),
            _stk_spec("stk-sap-3", "Vivek Deshpande", "Test Verification Lead", "Engineering", "v.deshpande@sahyadriavionics.in", "2026-11-18", "DPDP Sec 3(c)(ii) B2B Legitimate", "Runs EMI/EMC chamber checks."),
        ],
        claims_spec=[
            ("claim-sap-1", "FY26 Avionics Spend", "INR 33.5 Lakhs rad-hard FPGA & MIL connector sets", "commercial", EpistemicKind.OBSERVED_FACT, "tally_prime", "Tally Prime FY26 Ledger", "2026-12-24", "Clean FY26 defence billing.", False, None),
        ],
        timeline_spec=[
            ("2024-04-15", "Commercial", "FY24 avionics dev-kit contract", "INR 21.0L initial FPGA eval order.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Superseded FY24 baseline.", "2026-03-31"),
            ("2025-11-20", "Statutory", "DO-254 Stage A review passed", "Avionics safety documentation approved.", EpistemicKind.OBSERVED_FACT, "probe42", "Review minutes logged.", None),
            ("2026-04-06", "Commercial", "FY26 contract INR 33.5L active", "Expanded connector + FPGA schedule.", EpistemicKind.OBSERVED_FACT, "tally_prime", "Signed FY26 MSA.", None),
            ("2026-12-19", "Commercial", "EMI/EMC chamber slot booked", "Joint validation with Ambad Foundry harnesses.", EpistemicKind.OBSERVED_FACT, "hubspot", "Chamber booking note.", None),
        ],
        bom_spec=[("XIL-KINTEX-US", "Avionics FPGA Module", 60, "ACTIVE", None)],
        tender_spec=[],
        ticket_spec=[],
        deal_spec=[("DO-254 Production Lot", "proposal", 28.0, "2027-04-10", "2026-11-25")],
        comm_spec=[("email", "inbound", "MIL Connector Cross-Ref", "Requested shared inventory pool with Nashik.", "2026-12-19T14:20:00Z")],
        draft_subject="Unified MIL-38999 lot pricing (Nashik + Pune)",
        draft_body="Aligning avionics & foundry deliveries.",
    )

    # Conglomerate 6: National Research Institutes Consortium (2 accounts — Academic + minor protection + EOL Jetson Nano!)
    lab = _build_rich_account(
        acc_id="iisc-autonomous-systems-lab",
        name="National Robotics & Autonomous Systems Lab",
        industry="Academic Research & Robotics Lab",
        region="Bengaluru, Karnataka (KA-BLR)",
        owner="Ananya Iyer",
        arr=9.8,
        old_arr=6.4,
        territory="KA-BLR",
        group_name="National Research Institutes Consortium",
        legal_entity="Autonomous Systems Foundation Lab",
        pan="AAATN1122K",
        gstin="29AAATN1122K1Z0",
        site_name="Mathikere Campus Robotics Lab 4",
        coverage=[
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-20"),
            CoverageCheck(source="Commercial Credit Bureau", state=CheckCoverageState.NOT_CHECKED),
        ],
        nodes_spec=[
            _node_spec("lab-grp", "National Research Institutes Consortium", HierarchyTier.COMMERCIAL_GROUP, 1, "parent_group", "KA-BLR", "gem", "GeM Academic Consortium Registry", "Public research institutes consortium spanning Bengaluru & Chennai labs."),
            _node_spec("lab-legal", "Autonomous Systems Foundation Lab", HierarchyTier.LEGAL_ENTITY, 0, "focal", "KA-BLR", "gstn", "GSTN Exempt Research Trust", "Academic non-profit entity exempt from commercial credit scoring.", statutory_id="AAATN1122K", state_code="29"),
            _node_spec("lab-gst", "Mathikere KA-29 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "KA-BLR", "gstn", "GSTN 29AAATN1122K1Z0", "Karnataka academic grant tax registration.", statutory_id="29AAATN1122K1Z0", state_code="29"),
            _node_spec("lab-site", "Robotics Lab 4 (Academic)", HierarchyTier.SITE_OR_LAB, 2, "site", "KA-BLR", "gem", "GeM Bid #920114 Delivery Annex", "Classroom fleet lab requesting Orin Nano replacement for EOL Jetson Nano B01.", state_code="29"),
        ],
        edges_spec=[
            ("lab-grp", "lab-legal", "owns", EpistemicKind.OBSERVED_FACT, "ownership", "2024-04-01", "Consortium member affiliation."),
            ("lab-legal", "lab-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "Academic GSTIN registered."),
            ("lab-gst", "lab-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Grant equipment delivered to Lab 4."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-lab-1", "Prof. Arvind Krishnan", "Faculty Principal Investigator", "Engineering", "a.krishnan@roboticslab.ac.in", "2026-12-18", "DPDP Sec 3(c)(ii) Academic", "Grant PI — sole authorized outreach recipient.", is_champion=True),
            _stk_spec("stk-lab-minor", "Protected Minor/Student Record", "Student Intern (Protected)", "Engineering", "student-minor@roboticslab.ac.in", "2026-12-01", "DPDP Minor Guard — Tracking Blocked", "Minor/B2C student record isolated from commercial outreach.", is_minor=True),
            _stk_spec("stk-lab-3", "Dr. Kavita Rao", "Lab Equipment Coordinator", "Procurement", "k.rao@roboticslab.ac.in", "2026-11-20", "DPDP Sec 3(c)(ii) Academic", "Prepares GeM tender evaluation sheets."),
        ],
        claims_spec=[
            ("claim-lab-1", "Academic Dev-Kit Stage", "Jetson dev-kit classroom fleet (JETSON-NANO-B01 EOL replacement)", "technical", EpistemicKind.OBSERVED_FACT, "gem", "GeM Academic Procurement", "2026-12-24", "EOL notice triggers JETSON-ORIN-NANO-8 academic swap.", False, None),
            ("claim-lab-2", "Active GeM Bid", "Bid #GEM/2026/B/920114 (academic lab grant)", "statutory", EpistemicKind.OBSERVED_FACT, "gem", "GeM Tender Portal", "2026-12-24", "Grant tender open for FY26 classroom refresh.", False, None),
        ],
        timeline_spec=[
            ("2024-06-01", "Statutory", "DST grant FY24-25 approved", "INR 6.4L initial classroom dev-kit grant.", EpistemicKind.OBSERVED_FACT, "gem", "Prior grant cycle closed.", "2026-03-31"),
            ("2025-10-01", "Stewardship", "DPDP minor tracking guard applied", "Isolated student intern accounts from outreach.", EpistemicKind.OBSERVED_FACT, "hubspot", "Minor guard policy active.", None),
            ("2026-04-15", "Commercial", "FY26 academic refresh approved", "INR 9.8L Orin Nano migration budget.", EpistemicKind.OBSERVED_FACT, "gem", "Budget approved.", None),
            ("2026-12-24", "Statutory", "Academic GeM grant tender opened", "JETSON-NANO-B01 EOL requires Orin Nano 8GB pricing.", EpistemicKind.OBSERVED_FACT, "gem", "Bid #920114 posted.", None),
        ],
        bom_spec=[
            ("JETSON-NANO-B01", "Legacy Classroom Compute Kit", 40, "EOL", "JETSON-ORIN-NANO-8"),
            ("JETSON-ORIN-NANO-8", "Academic Replacement Kit", 40, "ACTIVE", None),
        ],
        tender_spec=[("GEM/2026/B/920114", "GeM", "Academic Robotics Dev-Kits", 9.8, "active", "2026-12-24")],
        ticket_spec=[],
        deal_spec=[("Academic Orin Nano Refresh", "proposal", 9.8, "2027-02-20", "2026-12-24")],
        comm_spec=[("email", "outbound", "Faculty-Only Academic Quote", "Routed strictly to Prof. Krishnan.", "2026-12-24T12:00:00Z")],
        draft_subject="Academic Orin Nano migration bundle (GeM #920114)",
        draft_body="Faculty-only outreach; student/minor records excluded automatically.",
    )

    nrw = _build_rich_account(
        acc_id="national-robotics-workshop",
        name="National Embedded Systems Workshop Centre",
        industry="Academic Research & Robotics Lab",
        region="Chennai, Tamil Nadu (TN-33)",
        owner="Ananya Iyer",
        arr=7.2,
        old_arr=4.8,
        territory="TN-33",
        group_name="National Research Institutes Consortium",
        legal_entity="Embedded Systems Research Trust",
        pan="AAATE2233M",
        gstin="33AAATE2233M1Z9",
        site_name="Guindy Embedded Workshop Wing",
        coverage=[
            CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-20"),
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-18"),
        ],
        nodes_spec=[
            _node_spec("nrw-legal", "Embedded Systems Research Trust", HierarchyTier.LEGAL_ENTITY, 0, "focal", "TN-33", "gstn", "GSTN Exempt Research Trust", "Consortium sister lab running embedded workshops in Chennai.", statutory_id="AAATE2233M", state_code="33"),
            _node_spec("nrw-gst", "Guindy TN-33 Tax Unit", HierarchyTier.TAX_UNIT, 1, "tax_unit", "TN-33", "gstn", "GSTN 33AAATE2233M1Z9", "Tamil Nadu academic workshop tax registration.", statutory_id="33AAATE2233M1Z9", state_code="33"),
            _node_spec("nrw-site", "Guindy Workshop Wing", HierarchyTier.SITE_OR_LAB, 2, "site", "TN-33", "hubspot", "Lab Equipment Log", "Bench-top oscilloscope & FPGA teaching wing.", state_code="33"),
        ],
        edges_spec=[
            ("nrw-legal", "nrw-gst", "has_tax_unit", EpistemicKind.OBSERVED_FACT, "registration", "2024-04-01", "TN-33 GSTIN mapped."),
            ("nrw-gst", "nrw-site", "operates", EpistemicKind.OBSERVED_FACT, "operations", "2024-04-01", "Workshop assets at Guindy wing."),
        ],
        stakeholders_spec=[
            _stk_spec("stk-nrw-1", "Prof. Rajeshwari Iyer", "Centre Director", "Engineering", "r.iyer@embworkshop.ac.in", "2026-12-15", "DPDP Sec 3(c)(ii) Academic", "Authorizes GeM workshop equipment purchases.", is_champion=True),
            _stk_spec("stk-nrw-2", "Subramanian V.", "Lab Technician Lead", "Operations", "subbu@embworkshop.ac.in", "2026-11-28", "DPDP Sec 3(c)(ii) Academic", "Tracks dev-board lifecycle replacements."),
            _stk_spec("stk-nrw-minor", "Workshop Trainee (Protected)", "Student Trainee (Protected)", "Engineering", "trainee-minor@embworkshop.ac.in", "2026-12-01", "DPDP Minor Guard — Tracking Blocked", "Protected minor/student record.", is_minor=True),
        ],
        claims_spec=[
            ("claim-nrw-1", "Grant Refresh Status", "INR 7.2L teaching FPGA kit grant renewal open", "commercial", EpistemicKind.OBSERVED_FACT, "gem", "GeM Academic Grant Log", "2026-12-20", "Grant renewal FY26 active.", False, None),
        ],
        timeline_spec=[
            ("2024-05-10", "Statutory", "FY24 lab grant disbursed", "INR 4.8L initial FPGA kits.", EpistemicKind.OBSERVED_FACT, "gem", "Closed FY24 grant.", "2026-03-31"),
            ("2025-11-01", "Stewardship", "DPDP trainee record protection", "Blocked behavioral profiling on minor trainees.", EpistemicKind.OBSERVED_FACT, "hubspot", "Policy audit.", None),
            ("2026-04-20", "Commercial", "FY26 teaching bench grant approved", "INR 7.2L approved for Guindy wing.", EpistemicKind.OBSERVED_FACT, "gem", "Grant sanction letter.", None),
            ("2026-12-20", "Statutory", "Bench FPGA refresh bid posted", "Evaluating academic pricing options.", EpistemicKind.OBSERVED_FACT, "gem", "GeM tender snippet.", None),
        ],
        bom_spec=[("DIG-BASYS3", "Teaching FPGA Board", 30, "ACTIVE", None)],
        tender_spec=[("GEM/2026/B/920890", "GeM", "Teaching FPGA Kits", 7.2, "active", "2026-12-20")],
        ticket_spec=[],
        deal_spec=[("Guindy Bench Refresh", "discovery", 7.2, "2027-03-15", "2026-12-20")],
        comm_spec=[("email", "outbound", "Academic FPGA Kit Quote", "Sent faculty-only pricing to Prof. Rajeshwari.", "2026-12-20T13:30:00Z")],
        draft_subject="Academic FPGA bench kit quote",
        draft_body="Faculty-only academic discount schedule.",
    )

    return [bpr, bal, kav, kbt, vrd, ind, dam, sp, dec, ddp, sah, sap, lab, nrw]


def build_relational_node_uuid_map(accounts: list[AccountRecord]) -> dict[str, str]:
    """Map every logical GraphNode id and person:<id> to its exact Postgres 17 entity UUID."""
    mapping: dict[str, str] = {}
    for acc in accounts:
        gid = u(f"grp:{acc.hierarchy.commercial_group}")
        eid = u(f"ent:{acc.id}")
        sid = u(f"site:{acc.id}")
        for node in acc.graph_nodes:
            if node.tier == HierarchyTier.COMMERCIAL_GROUP:
                mapping[node.id] = gid
            elif node.tier == HierarchyTier.LEGAL_ENTITY:
                mapping[node.id] = u(f"ent-node:{node.id}") if node.hop != 0 else eid
            elif node.tier == HierarchyTier.TAX_UNIT and node.statutory_id:
                mapping[node.id] = u(f"tax:{acc.id}:{node.statutory_id}")
            elif node.tier == HierarchyTier.SITE_OR_LAB:
                mapping[node.id] = u(f"site-node:{node.id}") if node.id not in {f"{acc.id}-site"} else sid
            else:
                mapping[node.id] = u(f"site-node:{node.id}")
        for stk in acc.stakeholders:
            mapping[f"person:{stk.id}"] = u(f"contact:{acc.id}:{stk.id}")
    return mapping


def build_global_graph_edges(accounts: list[AccountRecord]) -> list[GraphEdgeData]:
    """Assemble all hierarchy, buying-committee, sibling, and cross-account edges (250-420 band)."""
    edges: list[GraphEdgeData] = []
    seen: set[str] = set()

    def _add(edge: GraphEdgeData) -> None:
        if edge.id not in seen:
            seen.add(edge.id)
            edges.append(edge)

    group_root_by_name: dict[str, str] = {}
    legal_by_acc: dict[str, str] = {}
    for acc in accounts:
        for gn in acc.graph_nodes:
            if gn.tier == HierarchyTier.COMMERCIAL_GROUP and acc.hierarchy.commercial_group not in group_root_by_name:
                group_root_by_name[acc.hierarchy.commercial_group] = gn.id
            if gn.tier == HierarchyTier.LEGAL_ENTITY and gn.hop == 0:
                legal_by_acc[acc.id] = gn.id

    for acc in accounts:
        for e in acc.graph_edges:
            _add(e)

        legal_id = legal_by_acc.get(acc.id, acc.graph_nodes[0].id)
        site_nodes = [n for n in acc.graph_nodes if n.tier == HierarchyTier.SITE_OR_LAB]
        tax_nodes = [n for n in acc.graph_nodes if n.tier == HierarchyTier.TAX_UNIT]
        grp_root = group_root_by_name.get(acc.hierarchy.commercial_group)
        if grp_root and grp_root != legal_id and not any(e.source == grp_root and e.target == legal_id for e in edges):
            _add(
                GraphEdgeData(
                    id=f"e-grp-link-{acc.id}",
                    source=grp_root,
                    target=legal_id,
                    label="consolidates",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    relationship_kind="ownership",
                    provenance_id=acc.graph_nodes[0].provenance_id,
                    valid_from="2024-04-01",
                    ingested_at="2026-12-20T08:00:00Z",
                )
            )
        if grp_root and tax_nodes:
            _add(
                GraphEdgeData(
                    id=f"e-grp-tax-{acc.id}",
                    source=grp_root,
                    target=tax_nodes[0].id,
                    label="rolls_up_tax",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    relationship_kind="tax_rollup",
                    provenance_id=tax_nodes[0].provenance_id,
                    valid_from="2024-04-01",
                    ingested_at="2026-12-20T08:00:00Z",
                )
            )

        primary_stk_node: str | None = None
        prev_stk_node: str | None = None
        for idx, stk in enumerate(acc.stakeholders):
            pnode_id = f"person:{stk.id}"
            rel_label = "champion_for" if stk.is_champion else ("blocker_on" if stk.is_blocker else "works_at")
            _add(
                GraphEdgeData(
                    id=f"e-stk-legal-{acc.id}-{stk.id}",
                    source=pnode_id,
                    target=legal_id,
                    label=rel_label,
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    relationship_kind="stakeholder",
                    provenance_id=stk.provenance_id,
                    valid_from=stk.valid_from or "2024-06-01",
                    valid_until=stk.valid_until,
                    ingested_at=stk.ingested_at or "2026-12-20T09:00:00Z",
                )
            )
            if site_nodes:
                target_site = site_nodes[idx % len(site_nodes)].id
                _add(
                    GraphEdgeData(
                        id=f"e-stk-site-{acc.id}-{stk.id}",
                        source=pnode_id,
                        target=target_site,
                        label="based_at",
                        epistemic=EpistemicKind.AI_INFERENCE,
                        relationship_kind="location",
                        provenance_id=stk.provenance_id,
                        confidence=0.82,
                        valid_from=stk.valid_from or "2024-06-01",
                        ingested_at=stk.ingested_at or "2026-12-20T09:00:00Z",
                    )
                )
            if tax_nodes and (stk.department in {"Procurement", "Finance", "Operations"} or stk.is_champion):
                _add(
                    GraphEdgeData(
                        id=f"e-stk-tax-{acc.id}-{stk.id}",
                        source=pnode_id,
                        target=tax_nodes[idx % len(tax_nodes)].id,
                        label="approves_po_under" if stk.department in {"Procurement", "Finance"} else "operates_under",
                        epistemic=EpistemicKind.AI_INFERENCE,
                        relationship_kind="commercial_authority",
                        provenance_id=stk.provenance_id,
                        confidence=0.81,
                        valid_from=stk.valid_from or "2024-06-01",
                        ingested_at=stk.ingested_at or "2026-12-20T09:00:00Z",
                    )
                )
            if primary_stk_node is None:
                primary_stk_node = pnode_id
            else:
                _add(
                    GraphEdgeData(
                        id=f"e-stk-team-{acc.id}-{stk.id}",
                        source=pnode_id,
                        target=primary_stk_node,
                        label="collaborates_with",
                        epistemic=EpistemicKind.OBSERVED_FACT,
                        relationship_kind="committee",
                        provenance_id=stk.provenance_id,
                        valid_from=stk.valid_from or "2024-06-01",
                        ingested_at=stk.ingested_at or "2026-12-20T09:00:00Z",
                    )
                )
            if prev_stk_node and prev_stk_node != primary_stk_node:
                _add(
                    GraphEdgeData(
                        id=f"e-stk-peer-{acc.id}-{stk.id}",
                        source=prev_stk_node,
                        target=pnode_id,
                        label="coordinates_with",
                        epistemic=EpistemicKind.AI_INFERENCE,
                        relationship_kind="committee",
                        provenance_id=stk.provenance_id,
                        confidence=0.79,
                        valid_from=stk.valid_from or "2024-06-01",
                        ingested_at=stk.ingested_at or "2026-12-20T09:00:00Z",
                    )
                )
            prev_stk_node = pnode_id

    # Cross-account / cross-conglomerate executive & sibling edges
    cross_links = [
        ("e-cross-neha-move", "person:stk-bal-2", "person:stk-kav-2", "moved_to_role", EpistemicKind.OBSERVED_FACT, "champion_move", "2025-10-16"),
        ("e-cross-priya-shared", "person:stk-bpr-2", "person:stk-bal-1", "same_person", EpistemicKind.OBSERVED_FACT, "identity", "2024-06-01"),
        ("e-cross-bajaj-sib", "bpr-legal", "bal-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT, "sibling", "2024-04-01"),
        ("e-cross-kavach-sib", "kav-legal", "kbt-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT, "sibling", "2024-04-01"),
        ("e-cross-deccan-sib", "dec-legal", "ddp-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT, "sibling", "2024-04-01"),
        ("e-cross-sah-sib", "sah-legal", "sap-legal", "sibling_group_peer", EpistemicKind.OBSERVED_FACT, "sibling", "2024-04-01"),
        ("e-cross-lab-sib", "lab-legal", "nrw-legal", "consortium_peer", EpistemicKind.OBSERVED_FACT, "sibling", "2024-04-01"),
        ("e-cross-warm-neha", "person:stk-kav-2", "bpr-sib-lab", "warm_intro_bridge", EpistemicKind.AI_INFERENCE, "warm_intro", "2025-10-16"),
        ("e-cross-supplier-dam", "dam-legal", "bpr-legal", "supplies_enclosures", EpistemicKind.AI_INFERENCE, "supply_chain", "2025-05-01"),
        ("e-cross-supplier-sp", "sp-legal", "ind-legal", "grid_ecosystem_peer", EpistemicKind.AI_INFERENCE, "ecosystem", "2026-04-01"),
        ("e-cross-deccan-adc", "person:stk-dec-1", "person:stk-ddp-1", "shared_bom_review", EpistemicKind.OBSERVED_FACT, "committee", "2026-12-16"),
        ("e-cross-sah-mil", "person:stk-sah-1", "person:stk-sap-1", "shared_mil_program", EpistemicKind.OBSERVED_FACT, "committee", "2026-12-19"),
        ("e-cross-lab-gem", "person:stk-lab-1", "person:stk-nrw-1", "joint_grant_review", EpistemicKind.AI_INFERENCE, "committee", "2026-12-20"),
    ]
    fallback_prov = accounts[0].claims[0].provenance_id
    for cid, src, dst, lbl, ep, rk, vf in cross_links:
        _add(
            GraphEdgeData(
                id=cid,
                source=src,
                target=dst,
                label=lbl,
                epistemic=ep,
                relationship_kind=rk,
                provenance_id=fallback_prov,
                confidence=0.92 if ep == EpistemicKind.OBSERVED_FACT else 0.77,
                valid_from=vf,
                ingested_at="2026-12-21T08:00:00Z",
            )
        )

    return edges


def build_source_documents(accounts: list[AccountRecord]) -> list[SourceDocumentRecord]:
    docs: list[SourceDocumentRecord] = []
    for acc in accounts:
        docs.extend(acc.source_documents.values())
    return docs


def build_signals() -> list[SignalItem]:
    return [
        SignalItem(id="sig-01", account_id="bajaj-precision-robotics", account_name="Bajaj Precision Robotics Pvt. Ltd.", title="EOL JETSON-AGX-XAVIER & NRND Gate Driver Swap", bucket="Hardware Design-In", owner="Rohan Deshmukh", detected_at="2026-12-25", actionable=False, suppressed_by_fire=True, suppressed_by_dpdp=False, suppression_reason="Paused by P1 operational fire ZENDESK-8841", epistemic=EpistemicKind.AI_INFERENCE, severity_tier="daily_digest", recommended_action="Hold commercial pitch until ZENDESK-8841 closes; prep FAE migration pack.", draft_subject="Orin Migration Pack (Held)", draft_body="Draft held behind P1 circuit breaker.", provenance_summary="BOM + Zendesk + Lifecycle Catalog"),
        SignalItem(id="sig-02", account_id="kavach-ev-powertrains", account_name="Kavach EV Powertrains Pvt. Ltd.", title="GeM Bid #884210 Traction Controller Expansion", bucket="Expansion", owner="Ananya Iyer", detected_at="2026-12-24", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="critical_push", recommended_action="Confirm 1000-unit Q2 BOM pricing prior to tender close.", draft_subject="GeM #884210 Component Readiness", draft_body="Confirming lead times for 48V traction controller kitting.", provenance_summary="GeM Tender + Tally Prime"),
        SignalItem(id="sig-03", account_id="gujarat-solar-microgrids", account_name="SuryaPulse Microgrids Pvt. Ltd.", title="NRND TI-LM2596 -> TI-TPS54331 Migration", bucket="Hardware Design-In", owner="Karthik Reddy", detected_at="2026-12-26", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="critical_push", recommended_action="Share pin-compatible regulator migration schematic before DFM lock.", draft_subject="TI-TPS54331 DFM Migration Kit", draft_body="Reference schematic ready for Sanand engineering team.", provenance_summary="BOM + Tally Prime"),
        SignalItem(id="sig-04", account_id="bajaj-automation-labs", account_name="Bajaj Automation Research Labs Pvt. Ltd.", title="Sibling Group Cross-Sell: Shared Carrier PCB", bucket="Expansion", owner="Ananya Iyer", detected_at="2026-12-23", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.AI_INFERENCE, severity_tier="daily_digest", recommended_action="Loop in Priya Nair to standardize Orin carrier across Chakan & Bengaluru.", draft_subject="Standardize Carrier PCB Across Sites", draft_body="Leveraging existing Bajaj Engineering Holdings design specs.", provenance_summary="Commercial Group Graph + HubSpot"),
        SignalItem(id="sig-05", account_id="indus-grid-telematics", account_name="Indus Grid Telematics Solutions", title="GeM Smart Grid RTU Follow-On", bucket="Statutory", owner="Meera Nair", detected_at="2026-12-24", actionable=False, suppressed_by_fire=True, suppressed_by_dpdp=False, suppression_reason="Paused by P2 operational fire ZENDESK-9012", epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="daily_digest", recommended_action="Verify OTA rollback first before proposing GeM tender bundle.", draft_subject="RTU OTA Verification (Held)", draft_body="Held pending P2 ZENDESK-9012 closure.", provenance_summary="GeM Tender + Zendesk"),
        SignalItem(id="sig-06", account_id="sahyadri-aerospace-foundry", account_name="Sahyadri Aerospace & Composites Pvt. Ltd.", title="Nagpur MIHAN SEZ Dual-Rail Harness Bid", bucket="Expansion", owner="Rohan Deshmukh", detected_at="2026-12-26", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="critical_push", recommended_action="Schedule technical review with Col. Sawant & VP Supply Chain.", draft_subject="MIHAN SEZ Harness Lead-Time Schedule", draft_body="MIL-grade connector inventory reserved for Q1.", provenance_summary="Tally + HubSpot"),
        SignalItem(id="sig-07", account_id="daman-precision-stamping", account_name="Daman Precision Stamping & Tooling", title="Legacy GSTIN State Code 26 Review Due", bucket="Statutory", owner="Rohan Deshmukh", detected_at="2026-12-21", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="weekly_review", recommended_action="Validate invoicing state code 26 vs 38 mapping before Q4 renewal.", draft_subject="Confirm GSTIN Billing Code", draft_body="Requesting confirmation of active dispatch GSTIN.", provenance_summary="GSTN Validator"),
        SignalItem(id="sig-08", account_id="bajaj-precision-robotics", account_name="Bajaj Precision Robotics Pvt. Ltd.", title="Hard-Bounce Suppression Blocked Outreach", bucket="Renewal Risk", owner="Rohan Deshmukh", detected_at="2026-12-22", actionable=False, suppressed_by_fire=False, suppressed_by_dpdp=True, suppression_reason="DPDP / <2% Bounce Gate: a.joshi@bajajrobotics.in hard-bounced", epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="weekly_review", recommended_action="Identify active procurement replacement via Suresh Kulkarni.", draft_subject="Blocked by Suppression List", draft_body="Never sent — suppressed globally.", provenance_summary="Unified Suppression Store"),
        SignalItem(id="sig-09", account_id="iisc-autonomous-systems-lab", account_name="National Robotics & Autonomous Systems Lab", title="Student Outreach Excluded (DPDP Minor Guard)", bucket="Hardware Design-In", owner="Ananya Iyer", detected_at="2026-12-24", actionable=False, suppressed_by_fire=False, suppressed_by_dpdp=True, suppression_reason="Minor/B2C student record excluded from behavioral targeting", epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="weekly_review", recommended_action="Route JETSON-NANO-B01 EOL bundle strictly to Faculty PI.", draft_subject="Blocked for Minor Record", draft_body="Redirected to Prof. Arvind Krishnan.", provenance_summary="Minor Partition + GeM"),
        SignalItem(id="sig-10", account_id="deccan-medtech-devices", account_name="Deccan MedTech Diagnostics Pvt. Ltd.", title="ISO-13485 Evaluation Silicon Follow-Up", bucket="Renewal Risk", owner="Karthik Reddy", detected_at="2026-12-20", actionable=True, suppressed_by_fire=False, suppressed_by_dpdp=False, epistemic=EpistemicKind.OBSERVED_FACT, severity_tier="daily_digest", recommended_action="Verify QA Head contact (stale >90d) before quarterly business review.", draft_subject="Evaluation Silicon Traceability Pack", draft_body="Sending lot traceability documentation to Genome Valley lab.", provenance_summary="Tally + HubSpot"),
    ]


def build_matches() -> list[PossibleMatchCase]:
    return [
        PossibleMatchCase(
            id="pm-1",
            confidence=0.84,
            reason="Embedded 10-char PAN match across MH-27 and KA-29 GSTINs (AABCB4821K).",
            left=PossibleMatchSide(account_id="bajaj-precision-robotics", name="Bajaj Precision Robotics Pvt. Ltd.", source="HubSpot CRM", pan="AABCB4821K", gstin="27AABCB4821K1Z4", city="Pune", email="s.kulkarni@bajajrobotics.in"),
            right=PossibleMatchSide(name="Bajaj Precision Robotics — Bengaluru", source="Tally Prime", pan="AABCB4821K", gstin="29AABCB4821K1Z0", city="Bengaluru", email="accounts.blr@bajajrobotics.in"),
            survivorship_winner="left",
            status="pending",
        ),
        PossibleMatchCase(
            id="pm-2",
            confidence=0.61,
            reason="Fuzzy name overlap across CRM imports; blocked from auto-merge due to generic webmail.",
            shared_email_warning="Non-identifying shared webmail 'sales.india@gmail.com' detected on 14 unrelated records — manual verification required.",
            left=PossibleMatchSide(account_id="vardhman-drives-controls", name="Vardhman Drives & Controls LLP", source="Zoho CRM", pan="AABFV3318D", gstin="03AABFV3318D1Z5", city="Ludhiana", email="sales.india@gmail.com"),
            right=PossibleMatchSide(name="Vardhman Electric Drives Co.", source="HubSpot CRM", pan="UNKNOWN", gstin="UNKNOWN", city="Jalandhar", email="sales.india@gmail.com"),
            survivorship_winner="left",
            status="pending",
        ),
        PossibleMatchCase(
            id="pm-3",
            confidence=0.78,
            reason="Indian legal suffix + trade name fuzzy match (Splink Fellegi-Sunter 0.78).",
            left=PossibleMatchSide(account_id="sahyadri-aerospace-foundry", name="Sahyadri Aerospace & Composites Pvt. Ltd.", source="Probe42 MCA", pan="AABCS4412P", gstin="27AABCS4412P1Z6", city="Nashik", email="v.sawant@sahyadriaero.in"),
            right=PossibleMatchSide(name="Sahyadri Composites Nashik", source="GeM Portal", pan="UNKNOWN", gstin="27AABCS4412P1Z6", city="Nashik", email="tenders@sahyadriaero.in"),
            survivorship_winner="left",
            status="pending",
        ),
        PossibleMatchCase(
            id="pm-4",
            confidence=0.95,
            reason="Exact CIN & PAN match (pre-merge snapshot retained for one-click rollback).",
            left=PossibleMatchSide(account_id="gujarat-solar-microgrids", name="SuryaPulse Microgrids Pvt. Ltd.", source="Tally Prime", pan="AADCS8123R", gstin="24AADCS8123R1Z9", city="Ahmedabad", email="m.shah@suryapulse.in"),
            right=PossibleMatchSide(name="SuryaPulse Energy Gujarat", source="Zoho CRM", pan="AADCS8123R", gstin="24AADCS8123R1Z9", city="Sanand", email="ops@suryapulse.in"),
            survivorship_winner="left",
            status="merged",
        ),
    ]


def build_flags() -> list[FlaggedIssue]:
    return [
        FlaggedIssue(id="flag-1", account_id="bajaj-precision-robotics", account_name="Bajaj Precision Robotics Pvt. Ltd.", claim_label="Payment Terms Variance", note="Tally shows Net 60 while HubSpot CRM still lists Net 45 — please adjudicate survivorship.", reported_by="Rohan Deshmukh", reported_at="2026-12-26", status="open"),
        FlaggedIssue(id="flag-2", account_id="daman-precision-stamping", account_name="Daman Precision Stamping & Tooling", claim_label="Legacy GSTIN State Code 26", note="Verify whether invoices migrate from code 26 to merged UT code 38 mapping.", reported_by="Rohan Deshmukh", reported_at="2026-12-21", status="open"),
        FlaggedIssue(id="flag-3", account_id="indus-grid-telematics", account_name="Indus Grid Telematics Solutions", claim_label="Director Roster Lag (Probe42 vs Tofler)", note="DIR-12 filing shows 4 directors on Probe42 vs 3 on Tofler.", reported_by="Meera Nair", reported_at="2026-12-23", status="open"),
        FlaggedIssue(id="flag-4", account_id="deccan-medtech-devices", account_name="Deccan MedTech Diagnostics Pvt. Ltd.", claim_label="FY26 ARR Discrepancy", note="Confirmed INR 41.5L Tally actuals; INR 58.0L CRM value was unbooked pipeline.", reported_by="Karthik Reddy", reported_at="2026-12-22", status="resolved"),
    ]


def _parse_ts(val: str | None, fallback: datetime) -> datetime:
    if not val:
        return fallback
    txt = val.strip()
    if len(txt) == 10:
        return datetime.fromisoformat(f"{txt}T00:00:00+00:00")
    return datetime.fromisoformat(txt.replace("Z", "+00:00"))


def main() -> int:
    cfg = get_settings()
    mig_url = os.getenv("MIGRATION_DATABASE_URL", cfg.database_url)
    pg_url = mig_url.replace("postgresql+psycopg://", "postgresql://", 1)

    now = datetime.now(UTC)
    accounts = build_accounts()
    signals = build_signals()
    matches = build_matches()
    flags = build_flags()
    source_docs = build_source_documents(accounts)
    node_uuid_map = build_relational_node_uuid_map(accounts)
    global_edges = build_global_graph_edges(accounts)
    by_id = {a.id: a for a in accounts}

    auth = AuthContext(
        subject_id="seed-showcase",
        tenant_id=TENANT_ID,
        roles=["admin"],
        territories=[],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )

    print(f"[showcase] Seeding tenant={TENANT_ID} ({len(accounts)} accounts, {len(global_edges)} edges, {len(source_docs)} docs)...")
    repo = PostgresGraphRepository(database_url=cfg.database_url, settings=cfg)

    # Enrich matching showcase accounts with synthetic commerce/session/device/signal data
    # while keeping build_accounts() itself untouched for Phase 11 integrity checks.
    from pathlib import Path
    from app.graph.contracts import (
        CustomEntityRecord,
        DeviceRecord,
        EntityTypeDefinition,
        ExternalSignalRecord,
        OrderRecord,
        PostalAddress,
        PublicProspectRecord,
        SourceHealthEntry,
        WebSessionRecord,
    )

    syn_candidates = [
        Path("/app/app/ingestion/samples/synthetic_b2b_bundle.json"),
        Path(__file__).resolve().parent / "synthetic_b2b_bundle.json",
    ]
    syn_bundle: dict[str, Any] = {}
    for cand in syn_candidates:
        if cand.exists():
            syn_bundle = json.loads(cand.read_text(encoding="utf-8"))
            break

    syn_by_id = {
        str(a["id"]): a for a in syn_bundle.get("accounts", []) if isinstance(a, dict) and a.get("id")
    }
    enriched_accounts: list[AccountRecord] = []
    for idx, acc in enumerate(accounts):
        raw = syn_by_id.get(acc.id)
        if raw is None and syn_bundle.get("accounts"):
            # Attach deterministic synthetic slice from matching index so every showcase account has rich commerce/session context
            syn_list = syn_bundle["accounts"]
            raw = syn_list[idx % len(syn_list)]
        if raw is not None:
            acc = acc.model_copy(
                update={
                    "email_domains": list(raw.get("emailDomains") or acc.email_domains),
                    "phones": list(raw.get("phones") or acc.phones),
                    "addresses": [PostalAddress.model_validate(a) for a in (raw.get("addresses") or [])],
                    "product_categories": list(raw.get("productCategories") or []),
                    "orders": [OrderRecord.model_validate(o) for o in (raw.get("orders") or [])],
                    "web_sessions": [WebSessionRecord.model_validate(s) for s in (raw.get("webSessions") or [])],
                    "devices": [DeviceRecord.model_validate(d) for d in (raw.get("devices") or [])],
                    "external_signals": [ExternalSignalRecord.model_validate(es) for es in (raw.get("externalSignals") or [])],
                }
            )
        enriched_accounts.append(acc)
        repo.upsert_account(acc, auth)

    # Also persist remaining synthetic accounts that are not already in the 14 showcase accounts
    existing_ids = {a.id for a in enriched_accounts}
    for raw in syn_bundle.get("accounts", []):
        if not isinstance(raw, dict) or raw.get("id") in existing_ids:
            continue
        p_contact = raw.get("primaryContact") or {}
        prov_id = f"prov-{raw['id']}-syn"
        syn_acc = AccountRecord(
            id=str(raw["id"]),
            name=str(raw["name"]),
            trade_name=raw.get("tradeName"),
            industry=str(raw["industry"]),
            region=str(raw["region"]),
            owner=str(raw["owner"]),
            arr_inr_lakhs=float(raw["arrInrLakhs"]),
            tenant_id=TENANT_ID,
            territory=raw.get("territory"),
            hierarchy=HierarchyInfo.model_validate(raw["hierarchy"]),
            active_fire=ActiveFireInfo.model_validate(raw["activeFire"]),
            contested_cluster=ContestedClusterInfo.model_validate(raw["contestedCluster"]),
            coverage_checks=[
                CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
                CoverageCheck(source="DGFT Import Manifest", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            ],
            claims=[],
            stakeholders=[
                Stakeholder(
                    id=str(p_contact.get("id") or f"stk-{raw['id'][:6]}-1"),
                    name=str(p_contact.get("name") or "Primary Contact"),
                    role=str(p_contact.get("role") or "Decision Maker"),
                    department=str(p_contact.get("department") or "Engineering"),
                    email=str(p_contact.get("email") or "info@example.invalid"),
                    phone=p_contact.get("phone"),
                    last_verified_at="2026-12-20",
                    stale_over_90d=False,
                    suppressed=False,
                    consent_tag="DPDP Sec 3(c)(ii) B2B Legitimate",
                    provenance_id=prov_id,
                )
            ]
            if p_contact
            else [],
            graph_nodes=[
                GraphNodeData(
                    id=f"{raw['id']}-legal",
                    label=str(raw["name"]),
                    tier=HierarchyTier.LEGAL_ENTITY,
                    statutory_id=str(raw["hierarchy"]["pan"]),
                    state_code=str(raw["hierarchy"]["gstin"])[:2],
                    hop=0,
                    relationship="focal",
                    account_id=str(raw["id"]),
                    provenance_id=prov_id,
                    tenant_id=TENANT_ID,
                    territory=raw.get("territory"),
                )
            ],
            graph_edges=[],
            timeline=[],
            provenance={
                prov_id: _mk_prov(
                    prov_id,
                    "tally_prime",
                    "Synthetic B2B Commerce Baseline",
                    f"Deterministic seeded account {raw['name']} with 6 itemized orders and 10 web sessions.",
                )
            },
            draft_outreach=DraftOutreach(
                subject=f"Follow-up with {raw['name']}",
                body="Prepared for human approval.",
                target_stakeholder_id=str(p_contact.get("id") or "stk-none"),
            ),
            email_domains=list(raw.get("emailDomains") or []),
            phones=list(raw.get("phones") or []),
            addresses=[PostalAddress.model_validate(a) for a in (raw.get("addresses") or [])],
            product_categories=list(raw.get("productCategories") or []),
            orders=[OrderRecord.model_validate(o) for o in (raw.get("orders") or [])],
            web_sessions=[WebSessionRecord.model_validate(s) for s in (raw.get("webSessions") or [])],
            devices=[DeviceRecord.model_validate(d) for d in (raw.get("devices") or [])],
            external_signals=[ExternalSignalRecord.model_validate(es) for es in (raw.get("externalSignals") or [])],
        )
        repo.upsert_account(syn_acc, auth)

    for raw_p in syn_bundle.get("prospects", []):
        if isinstance(raw_p, dict):
            prospect = PublicProspectRecord.model_validate({**raw_p, "tenantId": TENANT_ID})
            repo.upsert_prospect(prospect, auth)
    for raw_et in syn_bundle.get("entityTypes", []):
        if isinstance(raw_et, dict):
            repo.register_entity_type(EntityTypeDefinition.model_validate(raw_et), auth)
    for raw_ce in syn_bundle.get("customEntities", []):
        if isinstance(raw_ce, dict):
            repo.upsert_custom_entity(CustomEntityRecord.model_validate(raw_ce), auth)
    for src_name in ("tally_prime", "dgft_import_manifest", "gem_public_tenders", "probe42", "gstn", "company_careers_page"):
        repo.set_source_health(
            SourceHealthEntry(
                source_system=src_name,
                status="healthy",
                penalty=0.0,
                last_checked_at=now.isoformat(),
            ),
            auth,
        )

    for m in matches:
        repo.upsert_match(m, auth)

    with psycopg.connect(pg_url) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT set_config('app.current_tenant_id', %s, true)", (TENANT_ID,))
            cur.execute("SELECT set_config('app.bypass_territory_scope', 'true', true)")

            # Signals & Flags
            for sig in signals:
                cur.execute(
                    """
                    INSERT INTO ckg_signals (signal_id, tenant_id, payload, updated_at)
                    VALUES (%s, %s, %s::jsonb, now())
                    ON CONFLICT (tenant_id, signal_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
                    """,
                    (sig.id, TENANT_ID, sig.model_dump_json(by_alias=True)),
                )
            for flg in flags:
                cur.execute(
                    """
                    INSERT INTO ckg_stewardship_flags (flag_id, tenant_id, payload, updated_at)
                    VALUES (%s, %s, %s::jsonb, now())
                    ON CONFLICT (tenant_id, flag_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
                    """,
                    (flg.id, TENANT_ID, flg.model_dump_json(by_alias=True)),
                )

            # Recoverable pre-merge snapshot
            pm4 = matches[3]
            snap_payload = {
                "match": pm4.model_dump(mode="json", by_alias=True),
                "leftAccount": by_id["gujarat-solar-microgrids"].model_dump(mode="json", by_alias=True),
                "rightAccount": None,
            }
            cur.execute(
                """
                INSERT INTO ckg_match_snapshots (match_id, tenant_id, payload, created_at)
                VALUES (%s, %s, %s::jsonb, now())
                ON CONFLICT (tenant_id, match_id) DO NOTHING
                """,
                (pm4.id, TENANT_ID, json.dumps(snap_payload)),
            )

            for did in ("sig-02", "sig-03", "sig-06"):
                cur.execute(
                    """
                    INSERT INTO ckg_approved_drafts (draft_id, tenant_id, approved_at)
                    VALUES (%s, %s, now())
                    ON CONFLICT (tenant_id, draft_id) DO NOTHING
                    """,
                    (did, TENANT_ID),
                )

            # Write-back plans (4 states)
            wb_plans = [
                WriteBackPlan(plan_id="wb-previewed", tenant_id=TENANT_ID, target_system="hubspot", account_id="kavach-ev-powertrains", diffs=[WriteBackFieldDiff(field="payment_terms", before="Net 45", after="Net 30")], plan_sha256=sha("wb-previewed:kavach"), status="previewed", blocked_reasons=[], resolution_version=2, created_at=(now - timedelta(hours=3)).isoformat()),
                WriteBackPlan(plan_id="wb-approved", tenant_id=TENANT_ID, target_system="zoho_crm", account_id="gujarat-solar-microgrids", diffs=[WriteBackFieldDiff(field="gem_bid_id", before="", after="GEM/2026/B/912880")], plan_sha256=sha("wb-approved:suryapulse"), status="approved", blocked_reasons=[], resolution_version=3, created_at=(now - timedelta(hours=8)).isoformat(), approved_by="local-admin", approved_at=(now - timedelta(hours=6)).isoformat()),
                WriteBackPlan(plan_id="wb-blocked", tenant_id=TENANT_ID, target_system="salesforce", account_id="bajaj-precision-robotics", diffs=[WriteBackFieldDiff(field="contact_email", before="s.kulkarni@bajajrobotics.in", after="a.joshi@bajajrobotics.in")], plan_sha256=sha("wb-blocked:bajaj"), status="blocked", blocked_reasons=["Active operational fire open (ZENDESK-8841).", "DPDP suppression guard: field 'contact_email' references a suppressed contact."], resolution_version=4, created_at=(now - timedelta(days=1)).isoformat()),
                WriteBackPlan(plan_id="wb-executed", tenant_id=TENANT_ID, target_system="tally_prime", account_id="sahyadri-aerospace-foundry", diffs=[WriteBackFieldDiff(field="payment_terms", before="Net 45", after="Net 30")], plan_sha256=sha("wb-executed:sahyadri"), status="executed", blocked_reasons=[], resolution_version=5, created_at=(now - timedelta(days=2)).isoformat(), approved_by="local-admin", approved_at=(now - timedelta(days=2) + timedelta(minutes=30)).isoformat(), execution_mode="replay", executed_at=(now - timedelta(days=2) + timedelta(minutes=45)).isoformat(), remote_id="replay-wb-executed"),
            ]
            for plan in wb_plans:
                cur.execute(
                    """
                    INSERT INTO ckg_writeback_plans (tenant_id, plan_id, account_id, target_system, status, plan_sha256, payload, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, now(), now())
                    ON CONFLICT (tenant_id, plan_id) DO UPDATE SET status = EXCLUDED.status, payload = EXCLUDED.payload, updated_at = now()
                    """,
                    (TENANT_ID, plan.plan_id, plan.account_id, plan.target_system, plan.status, plan.plan_sha256, plan.model_dump_json(by_alias=False)),
                )

            # Brief snapshots, notes & decision logs
            snaps = [
                BriefSnapshot(snapshot_id="snap-bpr-01", tenant_id=TENANT_ID, account_id="bajaj-precision-robotics", account_name="Bajaj Precision Robotics Pvt. Ltd.", resolution_version=4, summary="Pre-call escalation brief: P1 ZENDESK-8841 open; hold NRND commercial pitch.", claim_count=4, active_fire_open=True, snapshot_sha256=sha("snap-bpr-01"), created_by="rohan.deshmukh", created_at=(now - timedelta(hours=5)).isoformat(), expires_at=(now + timedelta(days=7)).isoformat()),
                BriefSnapshot(snapshot_id="snap-kav-01", tenant_id=TENANT_ID, account_id="kavach-ev-powertrains", account_name="Kavach EV Powertrains Pvt. Ltd.", resolution_version=2, summary="GeM #884210 readiness snapshot with full buying committee mapped.", claim_count=4, active_fire_open=False, snapshot_sha256=sha("snap-kav-01"), created_by="ananya.iyer", created_at=(now - timedelta(days=1)).isoformat(), expires_at=(now + timedelta(days=7)).isoformat()),
                BriefSnapshot(snapshot_id="snap-sp-01", tenant_id=TENANT_ID, account_id="gujarat-solar-microgrids", account_name="SuryaPulse Microgrids Pvt. Ltd.", resolution_version=3, summary="Post-merge snapshot verifying Sanand DFM regulator migration.", claim_count=3, active_fire_open=False, snapshot_sha256=sha("snap-sp-01"), created_by="karthik.reddy", created_at=(now - timedelta(days=2)).isoformat(), expires_at=(now + timedelta(days=5)).isoformat()),
                BriefSnapshot(snapshot_id="snap-sah-01", tenant_id=TENANT_ID, account_id="sahyadri-aerospace-foundry", account_name="Sahyadri Aerospace & Composites Pvt. Ltd.", resolution_version=5, summary="MIHAN SEZ executive readout snapshot (INR 76L ARR).", claim_count=3, active_fire_open=False, snapshot_sha256=sha("snap-sah-01"), created_by="rohan.deshmukh", created_at=(now - timedelta(days=3)).isoformat(), expires_at=(now + timedelta(days=10)).isoformat()),
            ]
            for s in snaps:
                cur.execute(
                    "INSERT INTO ckg_brief_snapshots (tenant_id, snapshot_id, account_id, resolution_version, payload, expires_at) VALUES (%s, %s, %s, %s, %s::jsonb, %s) ON CONFLICT (tenant_id, snapshot_id) DO UPDATE SET payload = EXCLUDED.payload",
                    (TENANT_ID, s.snapshot_id, s.account_id, s.resolution_version, s.model_dump_json(by_alias=False), s.expires_at),
                )

            notes = [
                AccountNote(note_id="note-bpr-01", tenant_id=TENANT_ID, account_id="bajaj-precision-robotics", author_id="rohan.deshmukh", body="@priya.fae please attach Chakan cell-3 thermal trace before @ananya shares carrier updates with Bengaluru lab.", mentions=["priya.fae", "ananya"], created_at=(now - timedelta(hours=4)).isoformat()),
                AccountNote(note_id="note-bpr-02", tenant_id=TENANT_ID, account_id="bajaj-precision-robotics", author_id="priya.fae", body="Firmware v4.2.1 current limit cap ready for bench validation. @rohan hold commercial quote until sign-off.", mentions=["rohan"], created_at=(now - timedelta(hours=2)).isoformat()),
                AccountNote(note_id="note-kav-01", tenant_id=TENANT_ID, account_id="kavach-ev-powertrains", author_id="ananya.iyer", body="@neha confirmed warm intro path from Bajaj Automation Labs; @vikram reviewing GeM #884210 pricing.", mentions=["neha", "vikram"], created_at=(now - timedelta(hours=18)).isoformat()),
                AccountNote(note_id="note-vrd-01", tenant_id=TENANT_ID, account_id="vardhman-drives-controls", author_id="steward.bot", body="@steward manual PAN verification required — do not merge records sharing sales.india@gmail.com.", mentions=["steward"], created_at=(now - timedelta(days=1)).isoformat()),
                AccountNote(note_id="note-sp-01", tenant_id=TENANT_ID, account_id="gujarat-solar-microgrids", author_id="karthik.reddy", body="@meera approved Zoho write-back ready to execute in replay mode after GeM #912880 check.", mentions=["meera"], created_at=(now - timedelta(hours=12)).isoformat()),
            ]
            for n in notes:
                cur.execute(
                    "INSERT INTO ckg_account_notes (tenant_id, note_id, account_id, author_id, payload) VALUES (%s, %s, %s, %s, %s::jsonb) ON CONFLICT (tenant_id, note_id) DO UPDATE SET payload = EXCLUDED.payload",
                    (TENANT_ID, n.note_id, n.account_id, n.author_id, n.model_dump_json(by_alias=False)),
                )

            decisions = [
                ("dec-01", "kavach-ev-powertrains", "ananya.iyer", "meeting_booked", "Expansion", 2, "GeM bid scoping call booked"),
                ("dec-02", "kavach-ev-powertrains", "ananya.iyer", "pipeline_created", "Expansion", 2, "INR 1.4 Cr pipeline created"),
                ("dec-03", "kavach-ev-powertrains", "ananya.iyer", "closed_won", "Expansion", 2, "Advance tooling PO signed"),
                ("dec-04", "bajaj-automation-labs", "ananya.iyer", "signal_accepted", "Expansion", 2, "Sibling cross-sell play queued"),
                ("dec-05", "sahyadri-aerospace-foundry", "rohan.deshmukh", "meeting_booked", "Expansion", 5, "MIHAN SEZ executive review"),
                ("dec-06", "gujarat-solar-microgrids", "karthik.reddy", "meeting_booked", "Hardware Design-In", 3, "FAE migration workshop set"),
                ("dec-07", "gujarat-solar-microgrids", "karthik.reddy", "pipeline_created", "Hardware Design-In", 3, "TPS54331 volume migration"),
                ("dec-08", "bajaj-precision-robotics", "rohan.deshmukh", "brief_viewed", "Hardware Design-In", 4, "Pre-call brief viewed (P1 held)"),
                ("dec-09", "iisc-autonomous-systems-lab", "ananya.iyer", "closed_lost", "Hardware Design-In", 1, "Grant deferred to next FY"),
                ("dec-10", "indus-grid-telematics", "meera.nair", "signal_accepted", "Statutory", 1, "GeM RTU follow-on tracked"),
                ("dec-11", "daman-precision-stamping", "rohan.deshmukh", "territory_query", "Statutory", 1, "Legacy state 26 audit check"),
                ("dec-12", "sahyadri-aerospace-foundry", "rohan.deshmukh", "closed_won", "Statutory", 5, "Annual defense compliance cleared"),
                ("dec-13", "deccan-medtech-devices", "karthik.reddy", "closed_lost", "Renewal Risk", 2, "Q3 reorder delayed"),
                ("dec-14", "bajaj-precision-robotics", "rohan.deshmukh", "signal_accepted", "Renewal Risk", 4, "Replacement procurement contact requested"),
            ]
            for idx, (did, aid, actor, outcome, bucket, rver, note) in enumerate(decisions):
                entry = DecisionLogEntry(decision_id=did, tenant_id=TENANT_ID, account_id=aid, actor_id=actor, outcome=outcome, signal_bucket=bucket, resolution_version=rver, note=note, created_at=(now - timedelta(hours=idx * 5 + 1)).isoformat())  # type: ignore[arg-type]
                cur.execute(
                    "INSERT INTO ckg_decision_logs (tenant_id, decision_id, account_id, outcome, signal_bucket, payload) VALUES (%s, %s, %s, %s, %s, %s::jsonb) ON CONFLICT (tenant_id, decision_id) DO NOTHING",
                    (TENANT_ID, did, aid, outcome, bucket, entry.model_dump_json(by_alias=False)),
                )

            # 1) Real raw_episodes + ckg_source_documents FIRST so evidence_ids reference real UUIDs
            ep_by_prov: dict[str, str] = {}
            for doc in source_docs:
                ep_uuid = doc.episode_id or u(f"ep:{doc.source_system}:{doc.doc_id}")
                raw_json = json.dumps({"doc_id": doc.doc_id, "title": doc.title, "body": doc.body_text}, sort_keys=True)
                cur.execute(
                    """
                    INSERT INTO raw_episodes (episode_id, tenant_id, source_system, source_record_id, ingested_at, raw_payload, payload_hash, connector_metadata)
                    VALUES (%s::uuid, %s, %s, %s, %s, %s::jsonb, %s, %s::jsonb)
                    ON CONFLICT (episode_id) DO NOTHING
                    """,
                    (ep_uuid, TENANT_ID, doc.source_system, doc.doc_id, _parse_ts(doc.ingested_at, now), raw_json, sha(raw_json), json.dumps({"mode": "showcase_seed"})),
                )
                cur.execute(
                    """
                    INSERT INTO ckg_source_documents (tenant_id, doc_id, episode_id, source_system, title, mime_type, body_text, payload_hash, valid_from, ingested_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (tenant_id, doc_id) DO UPDATE SET body_text = EXCLUDED.body_text, title = EXCLUDED.title, payload_hash = EXCLUDED.payload_hash
                    """,
                    (TENANT_ID, doc.doc_id, ep_uuid, doc.source_system, doc.title, doc.mime_type, doc.body_text, doc.payload_hash, doc.valid_from, _parse_ts(doc.ingested_at, now)),
                )

            for acc in accounts:
                for pid, prec in acc.provenance.items():
                    ep_uuid = u(f"ep:prov:{pid}")
                    ep_by_prov[pid] = ep_uuid
                    body = json.dumps({"provenance_id": pid, "source_label": prec.source_label, "excerpt": prec.excerpt, "valid_from": prec.valid_from}, sort_keys=True)
                    cur.execute(
                        """
                        INSERT INTO raw_episodes (episode_id, tenant_id, source_system, source_record_id, ingested_at, raw_payload, payload_hash, connector_metadata)
                        VALUES (%s::uuid, %s, %s, %s, %s, %s::jsonb, %s, %s::jsonb)
                        ON CONFLICT (episode_id) DO NOTHING
                        """,
                        (ep_uuid, TENANT_ID, prec.connector, pid, _parse_ts(prec.ingested_at, now), body, sha(body), json.dumps({"account_id": acc.id, "mode": "showcase_seed"})),
                    )

            # 2) Normalized 4-tier relational hierarchy & contacts matching node_uuid_map
            for acc in accounts:
                gid = u(f"grp:{acc.hierarchy.commercial_group}")
                inst_type = "academic" if "Consortium" in acc.hierarchy.commercial_group else "enterprise"
                cur.execute(
                    """
                    INSERT INTO commercial_groups (group_id, tenant_id, canonical_name, institution_type, resolution_version, contested_review)
                    VALUES (%s::uuid, %s, %s, %s, %s, %s)
                    ON CONFLICT (group_id) DO UPDATE SET contested_review = EXCLUDED.contested_review, resolution_version = EXCLUDED.resolution_version
                    """,
                    (gid, TENANT_ID, acc.hierarchy.commercial_group, inst_type, acc.contested_cluster.resolution_version, acc.contested_cluster.is_contested),
                )
                eid = u(f"ent:{acc.id}")
                cur.execute(
                    """
                    INSERT INTO legal_entities (entity_id, tenant_id, group_id, legal_name, pan, cin, epistemic_tier, resolution_version)
                    VALUES (%s::uuid, %s, %s::uuid, %s, %s, %s, 'OBSERVED_FACT', %s)
                    ON CONFLICT (entity_id) DO NOTHING
                    """,
                    (eid, TENANT_ID, gid, acc.hierarchy.legal_entity, acc.hierarchy.pan[:10], acc.hierarchy.cin, acc.contested_cluster.resolution_version),
                )
                primary_tax_uuid = None
                for tn in acc.graph_nodes:
                    if tn.tier == HierarchyTier.LEGAL_ENTITY and tn.hop != 0:
                        sub_eid = node_uuid_map[tn.id]
                        cur.execute(
                            """
                            INSERT INTO legal_entities (entity_id, tenant_id, group_id, legal_name, pan, cin, epistemic_tier, resolution_version)
                            VALUES (%s::uuid, %s, %s::uuid, %s, %s, NULL, %s, 1)
                            ON CONFLICT (entity_id) DO NOTHING
                            """,
                            (sub_eid, TENANT_ID, gid, tn.label, (tn.statutory_id or "")[:10] or None, "OBSERVED_FACT"),
                        )
                    elif tn.tier == HierarchyTier.TAX_UNIT and tn.statutory_id:
                        tid = node_uuid_map[tn.id]
                        primary_tax_uuid = primary_tax_uuid or tid
                        st_code = (tn.state_code or tn.statutory_id[:2])[:2]
                        cur.execute(
                            """
                            INSERT INTO tax_units (tax_unit_id, tenant_id, entity_id, gstin_or_tan, unit_type, state_code, legacy_state_warning, status)
                            VALUES (%s::uuid, %s, %s::uuid, %s, 'GSTIN', %s, %s, 'active')
                            ON CONFLICT (tax_unit_id) DO NOTHING
                            """,
                            (tid, TENANT_ID, eid, tn.statutory_id, st_code, st_code in {"26", "38"}),
                        )
                sid = u(f"site:{acc.id}")
                site_type = "lab" if "lab" in acc.hierarchy.site_name.lower() else "plant"
                domain = acc.stakeholders[0].email.split("@", 1)[1] if acc.stakeholders and "@" in acc.stakeholders[0].email else None
                cur.execute(
                    """
                    INSERT INTO sites_or_labs (site_id, tenant_id, group_id, tax_unit_id, site_name, site_type, territory_id, domain)
                    VALUES (%s::uuid, %s, %s::uuid, %s::uuid, %s, %s, %s, %s)
                    ON CONFLICT (site_id) DO NOTHING
                    """,
                    (sid, TENANT_ID, gid, primary_tax_uuid, acc.hierarchy.site_name, site_type, acc.territory or "unassigned", domain),
                )
                for sn in acc.graph_nodes:
                    if sn.tier == HierarchyTier.SITE_OR_LAB:
                        sn_uuid = node_uuid_map[sn.id]
                        cur.execute(
                            """
                            INSERT INTO sites_or_labs (site_id, tenant_id, group_id, tax_unit_id, site_name, site_type, territory_id, domain)
                            VALUES (%s::uuid, %s, %s::uuid, %s::uuid, %s, %s, %s, %s)
                            ON CONFLICT (site_id) DO NOTHING
                            """,
                            (sn_uuid, TENANT_ID, gid, primary_tax_uuid, sn.label, "lab" if "lab" in sn.label.lower() else "plant", sn.territory or acc.territory or "unassigned", domain),
                        )
                for stk in acc.stakeholders:
                    cid = node_uuid_map[f"person:{stk.id}"]
                    basis = "section_3c_ii_publicly_available" if "3(c)(ii)" in stk.consent_tag else "legitimate_interest"
                    cur.execute(
                        """
                        INSERT INTO contacts (contact_id, tenant_id, site_id, territory_id, canonical_name, primary_email, primary_phone, title, persona, lawful_basis, notice_version, opt_out, stale)
                        VALUES (%s::uuid, %s, %s::uuid, %s, %s, %s, %s, %s, %s, %s, 'v2.1', %s, %s)
                        ON CONFLICT (contact_id) DO NOTHING
                        """,
                        (cid, TENANT_ID, sid, acc.territory or "unassigned", stk.name, stk.email, stk.phone, stk.role, stk.department, basis, stk.suppressed, stk.stale_over_90d),
                    )

            # 3) Clean reseed of showcase graph_edges & assertions using EXACT node_uuid_map + real episode UUIDs
            cur.execute("DELETE FROM graph_edges WHERE tenant_id = %s", (TENANT_ID,))
            seen_edge_triples: set[tuple[str, str, str]] = set()
            for edge in global_edges:
                src_uuid = node_uuid_map.get(edge.source)
                dst_uuid = node_uuid_map.get(edge.target)
                if not src_uuid or not dst_uuid or src_uuid == dst_uuid:
                    continue
                triple = (src_uuid, dst_uuid, edge.label)
                if triple in seen_edge_triples:
                    continue
                seen_edge_triples.add(triple)
                ev_uuid = ep_by_prov.get(edge.provenance_id or "", next(iter(ep_by_prov.values())))
                vf = _parse_ts(edge.valid_from, now - timedelta(days=365))
                vu = _parse_ts(edge.valid_until, now + timedelta(days=3650)) if edge.valid_until else datetime(2036, 12, 31, tzinfo=UTC)
                if vu <= vf:
                    vu = vf + timedelta(days=30)
                cur.execute(
                    """
                    INSERT INTO graph_edges (edge_id, tenant_id, src_id, dst_id, edge_type, epistemic_tier, confidence, valid_from, valid_until, ingested_at, invalidated_at, evidence_ids, territory_id)
                    VALUES (%s::uuid, %s, %s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, ARRAY[%s::uuid], %s)
                    ON CONFLICT DO NOTHING
                    """,
                    (
                        u(f"edge-global:{edge.id}"),
                        TENANT_ID,
                        src_uuid,
                        dst_uuid,
                        edge.label,
                        edge.epistemic.value,
                        edge.confidence,
                        vf,
                        vu,
                        _parse_ts(edge.ingested_at, now),
                        _parse_ts(edge.invalidated_at, now) if edge.invalidated_at else None,
                        ev_uuid,
                        "unassigned",
                    ),
                )

            # DPDP notices, grievances, erasures, suppressions, tombstones, minors, cursors, llm_spend, SCIM
            for ver, lang, exempt, body in [
                ("v2.1", "en", False, "ThinkGraph B2B privacy & provenance notice v2.1 (English)."),
                ("v2.1", "hi", True, "ThinkGraph DPDP Section 3(c)(ii) सूचना v2.1 (Hindi)."),
                ("v2.1", "mr", False, "ThinkGraph गोपनीयता सूचना v2.1 (Marathi)."),
                ("v2.1", "ta", False, "ThinkGraph தனியுரிமை அறிவிப்பு v2.1 (Tamil)."),
                ("v2.1", "te", False, "ThinkGraph గోప్యతా నోటీసు v2.1 (Telugu)."),
            ]:
                cur.execute(
                    "INSERT INTO dpdp_notices (notice_id, tenant_id, version, language_code, section_3c_ii_exempt, notice_text_sha256, published_at) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s) ON CONFLICT (notice_id) DO NOTHING",
                    (u(f"notice:{ver}:{lang}"), TENANT_ID, ver, lang, exempt, sha(body), now - timedelta(days=20)),
                )

            for gid_k, email, rtype, st, sub_at, due_at, res_at in [
                ("grv-01", "a.joshi@bajajrobotics.in", "erasure", "open", now - timedelta(days=5), now + timedelta(days=85), None),
                ("grv-02", "l.devi@deccanmedtech.in", "access", "in_review", now - timedelta(days=12), now + timedelta(days=78), None),
                ("grv-03", "ops@suryapulse.in", "correction", "resolved", now - timedelta(days=40), now + timedelta(days=50), now - timedelta(days=34)),
                ("grv-04", "legacy.vendor@example.in", "grievance", "open", now - timedelta(days=105), now - timedelta(days=15), None),
            ]:
                cur.execute(
                    "INSERT INTO grievance_requests (grievance_id, tenant_id, principal_hash, request_type, status, submitted_at, due_at, resolved_at) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (grievance_id) DO NOTHING",
                    (u(gid_k), TENANT_ID, hash_identifier(email, "email"), rtype, st, sub_at, due_at, res_at),
                )

            for ek, email, st, sent_at, exec_after, comp_at in [
                ("era-01", "pending.erasure@example.in", "scheduled_notice", now - timedelta(hours=10), now + timedelta(hours=38), None),
                ("era-02", "ready.erasure@example.in", "scheduled_notice", now - timedelta(hours=72), now - timedelta(hours=24), None),
                ("era-03", "former.buyer@example.in", "completed", now - timedelta(days=10), now - timedelta(days=8), now - timedelta(days=7)),
            ]:
                cur.execute(
                    "INSERT INTO erasure_jobs (erasure_job_id, tenant_id, principal_hash, status, notice_sent_at, execute_after, completed_at, identifier_type) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, 'email') ON CONFLICT (erasure_job_id) DO NOTHING",
                    (u(ek), TENANT_ID, hash_identifier(email, "email"), st, sent_at, exec_after, comp_at),
                )

            for sk, ident, idtype, ch, src in [
                ("sup-01", "a.joshi@bajajrobotics.in", "email", "email", "hard_bounce_550"),
                ("sup-02", "+919800001122", "phone", "whatsapp", "whatsapp_stop"),
                ("sup-03", "+919811112233", "phone", "phone", "dnd_registry"),
                ("sup-04", "former.buyer@example.in", "email", "all", "dpdp_erasure"),
            ]:
                cur.execute(
                    "INSERT INTO global_suppressions (suppression_id, tenant_id, identifier_hash, channel, source, suppressed_at) VALUES (%s::uuid, %s, %s, %s, %s, %s) ON CONFLICT (suppression_id) DO NOTHING",
                    (u(sk), TENANT_ID, hash_identifier(ident, idtype), ch, src, now - timedelta(days=4)),
                )

            for tk, ident, reason in [
                ("tmb-01", "former.buyer@example.in", "dpdp_erasure_completed"),
                ("tmb-02", "a.joshi@bajajrobotics.in", "permanent_hard_bounce"),
            ]:
                cur.execute(
                    "INSERT INTO suppression_tombstones (tombstone_id, tenant_id, identifier_hash, identifier_type, reason, erased_at) VALUES (%s::uuid, %s, %s, 'email', %s, %s) ON CONFLICT (tombstone_id) DO NOTHING",
                    (u(tk), TENANT_ID, hash_identifier(ident, "email"), reason, now - timedelta(days=3)),
                )

            for mk, inst, verified, chash in [
                ("min-01", "National Robotics & Autonomous Systems Lab", True, sha("consent-iisc-2026")),
                ("min-02", "IIT Madras Embedded Robotics Workshop", False, None),
            ]:
                cur.execute(
                    "INSERT INTO minor_student_records (record_id, tenant_id, institution_name, parental_consent_verified, consent_receipt_hash, behavioral_tracking_blocked) VALUES (%s::uuid, %s, %s, %s, %s, true) ON CONFLICT (record_id) DO NOTHING",
                    (u(mk), TENANT_ID, inst, verified, chash),
                )

            for src, cval, synced_at, count, err in [
                ("tally_prime", "fy26-inv-8904", now - timedelta(minutes=25), 142, None),
                ("hubspot", "hs-hsync-118", now - timedelta(minutes=40), 68, None),
                ("zendesk", "zd-cur-9012", now - timedelta(minutes=12), 19, None),
                ("probe42", "p42-2026-12-27", now - timedelta(hours=3), 14, None),
                ("gem", "gem-bids-q4", now - timedelta(hours=2), 18, None),
                ("zoho_crm", "zcrm-page-3", now - timedelta(hours=72), 27, None),
                ("tofler", "tof-2026-12-14", now - timedelta(days=14), 6, "HTTP 429 rate limit — backoff retry queued"),
                ("gstn", "gstn-batch-44", now - timedelta(hours=96), 14, "Timeout waiting for GSP sandbox gateway"),
            ]:
                cur.execute(
                    "INSERT INTO connector_sync_cursors (tenant_id, source_system, cursor_value, last_synced_at, last_record_count, last_error, updated_at) VALUES (%s, %s, %s, %s, %s, %s, now()) ON CONFLICT (tenant_id, source_system) DO UPDATE SET cursor_value = EXCLUDED.cursor_value, last_synced_at = EXCLUDED.last_synced_at, last_record_count = EXCLUDED.last_record_count, last_error = EXCLUDED.last_error, updated_at = now()",
                    (TENANT_ID, src, cval, synced_at, count, err),
                )

            for lk, prov_name, model, region, tier, cost in [
                ("llm-01", "local_vllm", "qwen2.5-14b-instruct", "local", "cheap", 0.00),
                ("llm-02", "local_vllm", "qwen2.5-32b-instruct", "local", "standard", 0.00),
                ("llm-03", "bedrock", "claude-haiku-in", "ap-south-1", "cheap", 12.40),
                ("llm-04", "bedrock", "claude-sonnet-in", "ap-south-1", "standard", 48.75),
                ("llm-05", "vertex", "gemini-2.5-pro", "asia-south1", "reasoning", 91.20),
                ("llm-06", "bedrock", "claude-sonnet-in", "ap-south-1", "standard", 36.60),
            ]:
                cur.execute(
                    "INSERT INTO llm_spend_ledger (entry_id, tenant_id, provider, model, region, tier, cost_inr, created_at) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (entry_id) DO NOTHING",
                    (u(lk), TENANT_ID, prov_name, model, region, tier, cost, now - timedelta(hours=8)),
                )

            for uk, ext, uname, dname, role, active, terrs in [
                ("scim-rohan", "ext-rohan", "rohan.deshmukh@thinkgraph.local", "Rohan Deshmukh", "rep", True, ["MH-27", "DD-26"]),
                ("scim-ananya", "ext-ananya", "ananya.iyer@thinkgraph.local", "Ananya Iyer", "rep", True, ["KA-BLR", "TN-33", "PB-03"]),
                ("scim-vikram", "ext-vikram", "vikram.sharma@thinkgraph.local", "Vikram Sharma", "steward", True, ["MH-27", "KA-BLR", "TN-33", "DL-NCR"]),
                ("scim-meera", "ext-meera", "meera.nair@thinkgraph.local", "Meera Nair", "manager", True, ["DL-NCR"]),
                ("scim-karthik", "ext-karthik", "karthik.reddy@thinkgraph.local", "Karthik Reddy", "rep", True, ["GJ-24", "TS-36"]),
            ]:
                uid = u(uk)
                cur.execute(
                    "INSERT INTO scim_users (user_id, tenant_id, external_id, user_name, display_name, role, active) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s) ON CONFLICT (user_id) DO UPDATE SET active = EXCLUDED.active, role = EXCLUDED.role",
                    (uid, TENANT_ID, ext, uname, dname, role, active),
                )
                for t in terrs:
                    cur.execute(
                        "INSERT INTO scim_territories (assignment_id, tenant_id, user_id, territory_id) VALUES (%s::uuid, %s, %s::uuid, %s) ON CONFLICT (assignment_id) DO NOTHING",
                        (u(f"scim-terr:{uk}:{t}"), TENANT_ID, uid, t),
                    )
            for gk, ext, dname, members in [
                ("grp-west-south", "ext-grp-ws", "West & South Field AEs", ["ext-rohan", "ext-ananya", "ext-karthik"]),
                ("grp-revops", "ext-grp-revops", "RevOps Data Stewards", ["ext-vikram"]),
                ("grp-managers", "ext-grp-mgr", "Regional Sales Leaders", ["ext-meera"]),
            ]:
                gid = u(gk)
                cur.execute(
                    "INSERT INTO scim_groups (group_id, tenant_id, external_id, display_name) VALUES (%s::uuid, %s, %s, %s) ON CONFLICT (group_id) DO NOTHING",
                    (gid, TENANT_ID, ext, dname),
                )
                for mext in members:
                    cur.execute(
                        "INSERT INTO scim_group_members (tenant_id, group_id, member_external_id) VALUES (%s, %s::uuid, %s) ON CONFLICT DO NOTHING",
                        (TENANT_ID, gid, mext),
                    )

        conn.commit()

    unique_prov = {pid for acc in accounts for pid in acc.provenance}
    unique_company = {n.id for acc in accounts for n in acc.graph_nodes}
    unique_people = {s.id for acc in accounts for s in acc.stakeholders}
    print(
        json.dumps(
            {
                "status": "SHOWCASE_SEEDED",
                "tenant_id": TENANT_ID,
                "conglomerates": len({a.hierarchy.commercial_group for a in accounts}),
                "accounts": len(accounts),
                "unique_company_nodes": len(unique_company),
                "unique_person_nodes": len(unique_people),
                "total_unique_nodes": len(unique_company) + len(unique_people),
                "global_edges": len(global_edges),
                "unique_provenance": len(unique_prov),
                "source_documents": len(source_docs),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
