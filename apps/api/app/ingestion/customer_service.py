"""End-to-end customer ingestion, normalization, ER matching, conflict detection, and graph generation."""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import Field

from app.er.blocking import EntityRecord
from app.er.matcher import EntityMatcher
from app.er.normalizer import (
    canonicalize_company_name,
    extract_email_domain,
    normalize_email,
    normalize_indian_phone,
    parse_cin,
    validate_gstin,
    validate_pan,
)
from app.er.resolution import resolve_survivorship
from app.graph.bitemporal import tag_contact_staleness
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    BomItemRecord,
    CamelModel,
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
    GraphRepository,
    HierarchyInfo,
    HierarchyTier,
    InvoiceRecord,
    PossibleMatchCase,
    PossibleMatchSide,
    ProvenanceConflict,
    ProvenanceRecord,
    SourceDocumentRecord,
    Stakeholder,
    SupportTicketRecord,
    TenderRecord,
    TimelineEvent,
)
from app.ingestion.models import EpisodeFormat
from app.ingestion.shadow_parser import parse_shadow_content


class RecordValidationError(CamelModel):
    line_number: int
    reason: str
    raw_excerpt: str = ""


class NormalizedCustomerPreview(CamelModel):
    source_record_id: str
    name: str
    canonical_name: str
    pan: str | None = None
    gstin: str | None = None
    cin: str | None = None
    state_code: str | None = None
    match_decision: Literal["NEW_CLUSTER", "AUTO_MERGE", "POSSIBLE_MATCH"]
    matched_account_id: str | None = None
    match_confidence: float = 0.0
    conflicts_detected: int = 0


class CustomerIngestionSummary(CamelModel):
    zero_mutations: bool
    records_received: int
    records_accepted: int
    records_rejected: int
    new_accounts_created: int
    accounts_merged: int
    possible_matches_queued: int
    conflicts_flagged: int
    errors: list[RecordValidationError]
    previews: list[NormalizedCustomerPreview]
    created_account_ids: list[str]
    merged_account_ids: list[str] = Field(default_factory=list)
    hierarchy_nodes_count: int = 0
    contacts_count: int = 0
    invoices_count: int = 0
    contracts_count: int = 0
    deals_count: int = 0
    tickets_count: int = 0
    bom_items_count: int = 0
    tenders_count: int = 0
    communications_count: int = 0
    edges_count: int = 0
    provenance_count: int = 0
    episodes_persisted: int = 0


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or f"acct-{uuid4().hex[:8]}"


def _account_to_entity_record(acc: AccountRecord) -> EntityRecord:
    primary_email = acc.stakeholders[0].email if acc.stakeholders else None
    domain = extract_email_domain(primary_email) if primary_email else None
    state_code = acc.hierarchy.gstin[:2] if len(acc.hierarchy.gstin) >= 2 else None
    city = acc.region.split(",")[0].strip() if acc.region else None
    return EntityRecord(
        xref_id=f"acct:{acc.id}",
        tenant_id=acc.tenant_id,
        source_system="ckg_repo",
        source_record_id=acc.id,
        episode_id=f"ep:{acc.id}",
        name=acc.name,
        pan=acc.hierarchy.pan,
        gstin=acc.hierarchy.gstin,
        cin=acc.hierarchy.cin,
        email=primary_email,
        domain=domain,
        city=city,
        state_code=state_code,
        recorded_at="2026-12-26",
    )


def _validate_and_normalize_row(
    row: Mapping[str, Any],
    *,
    line_number: int,
    source_system: str,
    tenant_id: str,
) -> tuple[dict[str, Any] | None, RecordValidationError | None]:
    raw_name = str(row.get("name") or row.get("company_name") or row.get("legal_entity") or "").strip()
    if not raw_name:
        return None, RecordValidationError(
            line_number=line_number,
            reason="Missing required customer 'name' / 'company_name'.",
            raw_excerpt=str(row)[:160],
        )

    raw_gstin = str(row.get("gstin") or "").strip()
    raw_pan = str(row.get("pan") or "").strip()
    raw_cin = str(row.get("cin") or "").strip()

    gstin_val: str | None = None
    pan_val: str | None = None
    cin_val: str | None = None
    state_code: str | None = None

    if raw_gstin and raw_gstin.upper() != "UNKNOWN":
        gst_res = validate_gstin(raw_gstin, verify_checksum=True)
        if not gst_res.is_valid:
            return None, RecordValidationError(
                line_number=line_number,
                reason=f"Invalid GSTIN '{raw_gstin}': {gst_res.error}",
                raw_excerpt=raw_name,
            )
        gstin_val = gst_res.gstin
        state_code = gst_res.state_code
        if not raw_pan and gst_res.pan:
            pan_val = gst_res.pan

    if raw_pan and raw_pan.upper() != "UNKNOWN":
        pan_res = validate_pan(raw_pan)
        if not pan_res.is_valid:
            return None, RecordValidationError(
                line_number=line_number,
                reason=f"Invalid PAN '{raw_pan}': {pan_res.error}",
                raw_excerpt=raw_name,
            )
        pan_val = pan_res.pan

    if gstin_val and pan_val and gstin_val[2:12] != pan_val:
        return None, RecordValidationError(
            line_number=line_number,
            reason=f"PAN '{pan_val}' does not match PAN embedded in GSTIN '{gstin_val}'.",
            raw_excerpt=raw_name,
        )

    if raw_cin:
        cin_res = parse_cin(raw_cin)
        if not cin_res.is_valid:
            return None, RecordValidationError(
                line_number=line_number,
                reason=f"Invalid CIN '{raw_cin}': {cin_res.error}",
                raw_excerpt=raw_name,
            )
        cin_val = cin_res.cin

    raw_email = str(row.get("email") or row.get("contact_email") or "").strip()
    norm_email = normalize_email(raw_email) if raw_email else None
    raw_phone = str(row.get("phone") or row.get("mobile") or "").strip()
    norm_phone: str | None = None
    if raw_phone:
        phone_res = normalize_indian_phone(raw_phone)
        if phone_res.is_valid:
            norm_phone = phone_res.e164

    arr_raw = row.get("arr_inr_lakhs") or row.get("arrInrLakhs") or row.get("arr") or 0.0
    try:
        arr_val = float(arr_raw)
        if arr_val < 0:
            raise ValueError("ARR cannot be negative")
    except (TypeError, ValueError):
        return None, RecordValidationError(
            line_number=line_number,
            reason=f"Invalid ARR value '{arr_raw}'.",
            raw_excerpt=raw_name,
        )

    canon_name = canonicalize_company_name(raw_name).core_name
    source_record_id = str(
        row.get("source_record_id") or row.get("id") or gstin_val or pan_val or _slugify(raw_name)
    ).strip()

    return (
        {
            "source_record_id": source_record_id,
            "name": raw_name,
            "canonical_name": canon_name,
            "commercial_group": str(row.get("commercial_group") or row.get("group") or raw_name).strip(),
            "industry": str(row.get("industry") or "B2B Manufacturing & Engineering").strip(),
            "city": str(row.get("city") or "Pune").strip(),
            "region": str(row.get("region") or f"{row.get('city') or 'India'} ({state_code or 'IN'})").strip(),
            "territory": str(row.get("territory") or (f"IN-{state_code}" if state_code else "IN-GEN")).strip(),
            "owner": str(row.get("owner") or "Unassigned").strip(),
            "arr_inr_lakhs": arr_val,
            "pan": pan_val,
            "gstin": gstin_val,
            "cin": cin_val,
            "state_code": state_code,
            "site_name": str(row.get("site_name") or f"{row.get('city') or 'Primary'} Operations Site").strip(),
            "email": norm_email,
            "phone": norm_phone,
            "contact_name": str(row.get("contact_name") or row.get("stakeholder_name") or "Primary Contact").strip(),
            "contact_role": str(row.get("contact_role") or "Decision Maker").strip(),
            "payment_terms": str(row.get("payment_terms") or "").strip() or None,
            "source_system": source_system,
            "tenant_id": tenant_id,
        },
        None,
    )


def _item_prov(
    *,
    connector: str,
    label: str,
    excerpt: str,
    valid_from: str,
    ingested_at: str,
    seed_hash: str,
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT,
    valid_until: str | None = None,
    invalidated_at: str | None = None,
    confidence: float = 0.96,
    source_doc_id: str | None = None,
    conflict_with: ProvenanceConflict | None = None,
    pid_prefix: str = "prov",
) -> ProvenanceRecord:
    pid = f"{pid_prefix}-{uuid4().hex[:8]}"
    digest = hashlib.sha256(f"{seed_hash}|{pid}|{label}|{excerpt}|{valid_from}".encode()).hexdigest()[:8]
    return ProvenanceRecord(
        id=pid,
        epistemic=epistemic,
        connector=connector,
        source_label=label,
        sha256_prefix=f"sha256:{digest}",
        valid_from=valid_from,
        valid_until=valid_until,
        ingested_at=ingested_at,
        invalidated_at=invalidated_at,
        excerpt=excerpt,
        confidence=confidence,
        source_doc_id=source_doc_id,
        conflict_with=conflict_with,
    )


def _build_account_from_normalized(
    norm: dict[str, Any],
    *,
    payload_hash: str,
    now_iso: str,
    is_contested: bool = False,
    contested_reason: str | None = None,
) -> AccountRecord:
    account_id = _slugify(norm["name"])
    today = now_iso[:10]
    pan_display = norm["pan"] or "PENDING"
    gstin_display = norm["gstin"] or "PENDING"
    state_code = norm["state_code"]
    src = norm["source_system"]
    srid = norm["source_record_id"]

    prov_map: dict[str, ProvenanceRecord] = {}

    def _reg(label: str, excerpt: str, *, confidence: float = 0.97) -> str:
        rec = _item_prov(
            connector=src,
            label=label,
            excerpt=excerpt,
            valid_from=today,
            ingested_at=now_iso,
            seed_hash=payload_hash,
            confidence=confidence,
        )
        prov_map[rec.id] = rec
        return rec.id

    p_stat = _reg(f"{src} Statutory ({srid})", f"Statutory record: PAN={pan_display}, GSTIN={gstin_display} for {norm['name']}.", confidence=0.99)
    claims: list[ClaimItem] = [
        ClaimItem(
            id=f"claim-{uuid4().hex[:8]}",
            label="Statutory Registration",
            value=f"PAN {pan_display} · GSTIN {gstin_display}",
            category="statutory",
            epistemic=EpistemicKind.OBSERVED_FACT,
            stale_over_90d=False,
            last_verified_at=today,
            provenance_id=p_stat,
            valid_from=today,
            ingested_at=now_iso,
        )
    ]
    if norm["arr_inr_lakhs"] > 0:
        p_arr = _reg(f"{src} Commercial ARR ({srid})", f"Reported annual revenue INR {norm['arr_inr_lakhs']:.1f} Lakhs for {norm['name']}.")
        claims.append(
            ClaimItem(
                id=f"claim-{uuid4().hex[:8]}",
                label="Annual Recurring Revenue",
                value=f"INR {norm['arr_inr_lakhs']:.1f} Lakhs",
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at=today,
                provenance_id=p_arr,
                valid_from=today,
                ingested_at=now_iso,
            )
        )
    if norm["payment_terms"]:
        p_terms = _reg(f"{src} Payment Terms ({srid})", f"Payment terms '{norm['payment_terms']}' captured for {norm['name']}.")
        claims.append(
            ClaimItem(
                id=f"claim-{uuid4().hex[:8]}",
                label="Payment Terms",
                value=norm["payment_terms"],
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at=today,
                provenance_id=p_terms,
                valid_from=today,
                ingested_at=now_iso,
            )
        )

    stakeholders: list[Stakeholder] = []
    if norm["email"]:
        p_stk = _reg(f"{src} Contact ({norm['contact_name']})", f"Contact {norm['contact_name']} ({norm['contact_role']}) email={norm['email']}.")
        stk = Stakeholder(
            id=f"stk-{uuid4().hex[:8]}",
            name=norm["contact_name"],
            role=norm["contact_role"],
            department="Commercial",
            email=norm["email"],
            phone=norm["phone"],
            last_verified_at=today,
            stale_over_90d=False,
            suppressed=False,
            consent_tag="DPDP Sec 3(c)(ii) B2B Legitimate",
            provenance_id=p_stk,
            valid_from=today,
            ingested_at=now_iso,
        )
        stakeholders = tag_contact_staleness([stk], reference_date=today)

    group_id = f"{account_id}-group"
    legal_id = f"{account_id}-legal"
    tax_id = f"{account_id}-tax"
    site_id = f"{account_id}-site"

    p_grp = _reg(f"{src} Group ({norm['commercial_group']})", f"Commercial group attribution: {norm['commercial_group']} parent of {norm['name']}.")
    p_leg = _reg(f"{src} Legal Entity ({norm['name']})", f"Legal entity {norm['name']} (PAN {pan_display}, CIN {norm['cin'] or 'N/A'}).")
    p_tax = _reg(f"{src} Tax Unit ({gstin_display})", f"GSTIN registration {gstin_display} (state {state_code or 'IN'}) for {norm['name']}.")
    p_site = _reg(f"{src} Site ({norm['site_name']})", f"Operating site {norm['site_name']} in {norm['region']}.")

    graph_nodes = [
        GraphNodeData(
            id=group_id,
            label=norm["commercial_group"],
            tier=HierarchyTier.COMMERCIAL_GROUP,
            entity_kind="company",
            hop=1,
            relationship="Parent Commercial Group",
            account_id=account_id,
            provenance_id=p_grp,
            direct_claim_ids=[claims[0].id],
            valid_from=today,
            ingested_at=now_iso,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=legal_id,
            label=norm["name"],
            tier=HierarchyTier.LEGAL_ENTITY,
            entity_kind="company",
            statutory_id=norm["pan"],
            state_code=state_code,
            hop=0,
            relationship="Focal Legal Entity",
            account_id=account_id,
            contested=is_contested,
            provenance_id=p_leg,
            direct_claim_ids=[claims[0].id],
            inherited_provenance_ids=[p_grp],
            valid_from=today,
            ingested_at=now_iso,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=tax_id,
            label=f"Tax Unit ({state_code or 'IN'})",
            tier=HierarchyTier.TAX_UNIT,
            entity_kind="company",
            statutory_id=norm["gstin"],
            state_code=state_code,
            hop=1,
            relationship="Registered GSTIN",
            account_id=account_id,
            provenance_id=p_tax,
            inherited_provenance_ids=[p_grp],
            valid_from=today,
            ingested_at=now_iso,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=site_id,
            label=norm["site_name"],
            tier=HierarchyTier.SITE_OR_LAB,
            entity_kind="company",
            state_code=state_code,
            hop=2,
            relationship="Primary Operations Site",
            account_id=account_id,
            provenance_id=p_site,
            inherited_provenance_ids=[p_grp],
            valid_from=today,
            ingested_at=now_iso,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
    ]

    pe_1 = _reg(f"{src} Edge OWNS_ENTITY", f"{norm['commercial_group']} owns {norm['name']}.")
    pe_2 = _reg(f"{src} Edge REGISTERED_GSTIN", f"{norm['name']} registered GSTIN {gstin_display}.")
    pe_3 = _reg(f"{src} Edge OPERATES_SITE", f"GSTIN {gstin_display} operates {norm['site_name']}.")
    graph_edges = [
        GraphEdgeData(id=f"e-{uuid4().hex[:6]}", source=group_id, target=legal_id, label="OWNS_ENTITY", epistemic=EpistemicKind.OBSERVED_FACT, relationship_kind="ownership", provenance_id=pe_1, valid_from=today, ingested_at=now_iso),
        GraphEdgeData(id=f"e-{uuid4().hex[:6]}", source=legal_id, target=tax_id, label="REGISTERED_GSTIN", epistemic=EpistemicKind.OBSERVED_FACT, relationship_kind="registration", provenance_id=pe_2, valid_from=today, ingested_at=now_iso),
        GraphEdgeData(id=f"e-{uuid4().hex[:6]}", source=tax_id, target=site_id, label="OPERATES_SITE", epistemic=EpistemicKind.OBSERVED_FACT, relationship_kind="operations", provenance_id=pe_3, valid_from=today, ingested_at=now_iso),
    ]

    p_tl = _reg(f"{src} Ingestion Event ({srid})", f"Account ingested from {src} on {today} (PAN={pan_display}, GSTIN={gstin_display}).")
    timeline = [
        TimelineEvent(
            id=f"tl-{uuid4().hex[:8]}",
            date=today,
            category="Statutory",
            title=f"Ingested via {src}",
            summary=f"Normalized PAN={pan_display}, GSTIN={gstin_display}",
            epistemic=EpistemicKind.OBSERVED_FACT,
            provenance_id=p_tl,
            valid_from=today,
            ingested_at=now_iso,
        )
    ]

    return AccountRecord(
        id=account_id,
        name=norm["name"],
        industry=norm["industry"],
        region=norm["region"],
        owner=norm["owner"],
        arr_inr_lakhs=norm["arr_inr_lakhs"],
        tenant_id=norm["tenant_id"],
        territory=norm["territory"],
        hierarchy=HierarchyInfo(
            commercial_group=norm["commercial_group"],
            legal_entity=norm["name"],
            pan=pan_display,
            cin=norm["cin"],
            gstin=gstin_display,
            site_name=norm["site_name"],
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(
            is_contested=is_contested,
            reason=contested_reason,
            resolution_version=1,
        ),
        coverage_checks=[
            CoverageCheck(
                source=src,
                state=CheckCoverageState.VERIFIED,
                checked_at=today,
            )
        ],
        claims=claims,
        stakeholders=stakeholders,
        graph_nodes=graph_nodes,
        graph_edges=graph_edges,
        timeline=timeline,
        provenance=prov_map,
        draft_outreach=DraftOutreach(
            subject=f"Introduction & Account Alignment — {norm['name']}",
            body=f"Sharing verified technical & commercial brief for {norm['name']}.",
            target_stakeholder_id=stakeholders[0].id if stakeholders else "none",
        ),
    )


def _try_parse_bundle(content: str) -> dict[str, Any] | None:
    stripped = content.lstrip("\ufeff").strip()
    if not stripped.startswith("{"):
        return None
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    if isinstance(parsed, dict) and parsed.get("schema_version") == "ckg.bundle.v1":
        return parsed
    return None


def _ingest_graph_bundle(
    bundle: dict[str, Any],
    *,
    repo: GraphRepository,
    auth: AuthContext,
    source_system: str,
    dry_run: bool,
) -> CustomerIngestionSummary:
    now_iso = datetime.now(UTC).isoformat()
    today = now_iso[:10]
    raw_accounts = bundle.get("accounts")
    if not isinstance(raw_accounts, list):
        return CustomerIngestionSummary(
            zero_mutations=dry_run,
            records_received=0,
            records_accepted=0,
            records_rejected=1,
            new_accounts_created=0,
            accounts_merged=0,
            possible_matches_queued=0,
            conflicts_flagged=0,
            errors=[RecordValidationError(line_number=1, reason="Bundle 'accounts' must be a list.", raw_excerpt="")],
            previews=[],
            created_account_ids=[],
        )

    bundle_src = str(bundle.get("source_system") or source_system).strip() or "bundle_import"
    source_docs: dict[str, SourceDocumentRecord] = {}
    for raw_doc in bundle.get("source_documents") or []:
        if not isinstance(raw_doc, dict) or not raw_doc.get("doc_id"):
            continue
        body_text = str(raw_doc.get("body_text") or "")
        doc = SourceDocumentRecord(
            doc_id=str(raw_doc["doc_id"]),
            episode_id=raw_doc.get("episode_id"),
            source_system=str(raw_doc.get("source_system") or bundle_src),
            title=str(raw_doc.get("title") or raw_doc["doc_id"]),
            mime_type=str(raw_doc.get("mime_type") or "text/plain"),
            body_text=body_text,
            payload_hash=hashlib.sha256(body_text.encode("utf-8")).hexdigest(),
            valid_from=str(raw_doc.get("valid_from") or today),
            ingested_at=str(raw_doc.get("ingested_at") or now_iso),
        )
        source_docs[doc.doc_id] = doc

    errors: list[RecordValidationError] = []
    previews: list[NormalizedCustomerPreview] = []
    created_ids: list[str] = []
    total_nodes = total_contacts = total_inv = total_ctr = total_deals = 0
    total_tkts = total_boms = total_tnds = total_comms = total_edges = total_prov = total_conflicts = 0
    default_doc_id = next(iter(source_docs), None)

    for idx, raw_acc in enumerate(raw_accounts, start=1):
        if not isinstance(raw_acc, dict):
            errors.append(RecordValidationError(line_number=idx, reason="Account entry must be an object.", raw_excerpt=str(raw_acc)[:120]))
            continue
        norm, err = _validate_and_normalize_row(raw_acc, line_number=idx, source_system=bundle_src, tenant_id=auth.tenant_id)
        if err is not None or norm is None:
            if err is not None:
                errors.append(err)
            continue

        acc_id = str(raw_acc.get("id") or _slugify(norm["name"])).strip()
        seed_hash = hashlib.sha256(json.dumps(raw_acc, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        prov_map: dict[str, ProvenanceRecord] = {}

        def _make_prov(
            label: str,
            excerpt: str,
            *,
            connector: str = bundle_src,
            epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT,
            valid_from: str = today,
            valid_until: str | None = None,
            ingested_at: str = now_iso,
            invalidated_at: str | None = None,
            conflict_with: ProvenanceConflict | None = None,
            doc_id: str | None = default_doc_id,
            _seed_hash: str = seed_hash,
            _prov_map: dict[str, ProvenanceRecord] = prov_map,
        ) -> str:
            rec = _item_prov(
                connector=connector,
                label=label,
                excerpt=excerpt,
                valid_from=valid_from,
                valid_until=valid_until,
                ingested_at=ingested_at,
                invalidated_at=invalidated_at,
                seed_hash=_seed_hash,
                epistemic=epistemic,
                source_doc_id=doc_id,
                conflict_with=conflict_with,
            )
            _prov_map[rec.id] = rec
            return rec.id

        conflicts_here = 0
        raw_conflict = raw_acc.get("conflicting_payment_terms")
        pt_conflict: ProvenanceConflict | None = None
        if isinstance(raw_conflict, dict) and raw_conflict.get("value"):
            conflicts_here += 1
            pt_conflict = ProvenanceConflict(
                source_label=str(raw_conflict.get("source_label") or "CRM"),
                value=str(raw_conflict["value"]),
                ingested_at=now_iso,
                excerpt=f"Conflicting payment terms '{raw_conflict['value']}' vs '{norm['payment_terms'] or 'N/A'}'.",
            )

        # Hierarchy nodes (unique provenance per node)
        graph_nodes: list[GraphNodeData] = []
        raw_nodes = raw_acc.get("hierarchy_nodes") or []
        for nd in raw_nodes:
            if not isinstance(nd, dict) or not nd.get("id"):
                continue
            tier_val = str(nd.get("tier") or "SITE_OR_LAB")
            tier_enum: HierarchyTier | Literal["PERSON"] = (
                "PERSON" if tier_val == "PERSON" else HierarchyTier(tier_val)
            )
            vf = str(nd.get("valid_from") or "2024-04-01")
            vu = str(nd["valid_until"]) if nd.get("valid_until") else None
            if vu and vu < vf:
                errors.append(RecordValidationError(line_number=idx, reason=f"Node {nd['id']} valid_until < valid_from.", raw_excerpt=str(nd["id"])))
                continue
            npid = _make_prov(
                f"{bundle_src} Node — {nd.get('label', nd['id'])}",
                str(nd.get("excerpt") or f"{nd.get('label', nd['id'])} ({tier_val})"),
                valid_from=vf,
                valid_until=vu,
                doc_id=nd.get("source_doc_id") or default_doc_id,
            )
            graph_nodes.append(
                GraphNodeData(
                    id=str(nd["id"]),
                    label=str(nd.get("label") or nd["id"]),
                    tier=tier_enum,
                    entity_kind="person" if tier_enum == "PERSON" else "company",
                    statutory_id=nd.get("statutory_id"),
                    state_code=nd.get("state_code"),
                    hop=int(nd.get("hop", 1)),  # type: ignore[arg-type]
                    relationship=str(nd.get("relationship") or "linked"),
                    account_id=acc_id,
                    provenance_id=npid,
                    valid_from=vf,
                    valid_until=vu,
                    ingested_at=now_iso,
                    tenant_id=auth.tenant_id,
                    territory=norm["territory"],
                )
            )
        if not graph_nodes:
            # Synthesize 4-tier nodes if omitted
            fallback = _build_account_from_normalized(norm, payload_hash=seed_hash, now_iso=now_iso)
            graph_nodes = fallback.graph_nodes
            prov_map.update(fallback.provenance)

        # Edges (unique provenance per edge)
        graph_edges: list[GraphEdgeData] = []
        for ei, ed in enumerate(raw_acc.get("edges") or [], start=1):
            if not isinstance(ed, dict) or not ed.get("source") or not ed.get("target"):
                continue
            ep = EpistemicKind(ed["epistemic"]) if ed.get("epistemic") in {"OBSERVED_FACT", "AI_INFERENCE"} else EpistemicKind.OBSERVED_FACT
            vf = str(ed.get("valid_from") or today)
            epid = _make_prov(
                f"{bundle_src} Edge — {ed.get('label', 'linked')}",
                str(ed.get("excerpt") or f"{ed['source']} -> {ed['target']} ({ed.get('label', 'linked')})"),
                epistemic=ep,
                valid_from=vf,
                valid_until=ed.get("valid_until"),
            )
            graph_edges.append(
                GraphEdgeData(
                    id=str(ed.get("id") or f"e-{acc_id}-{ei}"),
                    source=str(ed["source"]),
                    target=str(ed["target"]),
                    label=str(ed.get("label") or "linked"),
                    epistemic=ep,
                    relationship_kind=ed.get("relationship_kind"),
                    provenance_id=epid,
                    valid_from=vf,
                    valid_until=ed.get("valid_until"),
                    ingested_at=now_iso,
                )
            )

        # Contacts
        stakeholders: list[Stakeholder] = []
        for ci, ct in enumerate(raw_acc.get("contacts") or [], start=1):
            if not isinstance(ct, dict) or not ct.get("email"):
                continue
            em = normalize_email(str(ct["email"])) or str(ct["email"])
            ver = str(ct.get("last_verified_at") or today)
            cpid = _make_prov(f"{bundle_src} Contact — {ct.get('name', em)}", f"Contact {ct.get('name', em)} ({ct.get('role', 'Stakeholder')}) email={em}.", valid_from=ver)
            stakeholders.append(
                Stakeholder(
                    id=str(ct.get("id") or f"stk-{acc_id}-{ci}"),
                    name=str(ct.get("name") or em),
                    role=str(ct.get("role") or "Decision Maker"),
                    department=str(ct.get("department") or "Operations"),
                    email=em,
                    phone=ct.get("phone"),
                    last_verified_at=ver,
                    consent_tag=str(ct.get("consent_tag") or "DPDP Sec 3(c)(ii) B2B Legitimate"),
                    provenance_id=cpid,
                    is_champion=bool(ct.get("is_champion", False)),
                    is_blocker=bool(ct.get("is_blocker", False)),
                    job_changed=bool(ct.get("job_changed", False)),
                    suppressed=bool(ct.get("suppressed", False)),
                    valid_from=ver,
                    ingested_at=now_iso,
                )
            )
        stakeholders = tag_contact_staleness(stakeholders, reference_date=today)

        # Claims
        claims: list[ClaimItem] = []
        if norm["pan"] or norm["gstin"]:
            clm_stat_p = _make_prov(f"{bundle_src} Statutory Claim", f"PAN={norm['pan'] or 'PENDING'}, GSTIN={norm['gstin'] or 'PENDING'}", conflict_with=None)
            claims.append(ClaimItem(id=f"claim-{acc_id}-stat", label="Statutory Registration", value=f"PAN {norm['pan'] or 'PENDING'} · GSTIN {norm['gstin'] or 'PENDING'}", category="statutory", epistemic=EpistemicKind.OBSERVED_FACT, last_verified_at=today, provenance_id=clm_stat_p, valid_from=today, ingested_at=now_iso))
        if norm["payment_terms"]:
            clm_pt_p = _make_prov(f"{bundle_src} Payment Terms", f"Payment terms recorded as {norm['payment_terms']}.", conflict_with=pt_conflict)
            claims.append(ClaimItem(id=f"claim-{acc_id}-pt", label="Payment Terms", value=norm["payment_terms"], category="commercial", epistemic=EpistemicKind.OBSERVED_FACT, last_verified_at=today, provenance_id=clm_pt_p, valid_from=today, ingested_at=now_iso))

        # Commercial collections
        invoices: list[InvoiceRecord] = []
        for ii, iv in enumerate(raw_acc.get("invoices") or [], start=1):
            if not isinstance(iv, dict) or not iv.get("number"):
                continue
            amt = float(iv.get("amount_inr_lakhs", 0.0))
            if amt < 0:
                continue
            iss = str(iv.get("issued_at") or today)
            ip = _make_prov(f"Invoice {iv['number']}", f"Invoice {iv['number']} INR {amt:.1f}L ({iv.get('status', 'open')}).", valid_from=iss)
            invoices.append(InvoiceRecord(id=str(iv.get("id") or f"inv-{acc_id}-{ii}"), number=str(iv["number"]), amount_inr_lakhs=amt, status=iv.get("status", "open"), issued_at=iss, due_at=str(iv.get("due_at") or iss), gstin=iv.get("gstin") or norm["gstin"], valid_from=iss, ingested_at=now_iso, provenance_id=ip))

        contracts: list[ContractRecord] = []
        for ki, ctr in enumerate(raw_acc.get("contracts") or [], start=1):
            if not isinstance(ctr, dict) or not ctr.get("title"):
                continue
            sd = str(ctr.get("start_date") or today)
            ed = str(ctr.get("end_date") or sd)
            kp = _make_prov(f"Contract — {ctr['title']}", f"{ctr['title']} INR {float(ctr.get('value_inr_lakhs', 0)):.1f}L ({ctr.get('payment_terms', 'Net 30')}).", valid_from=sd)
            contracts.append(ContractRecord(id=str(ctr.get("id") or f"ctr-{acc_id}-{ki}"), title=str(ctr["title"]), value_inr_lakhs=float(ctr.get("value_inr_lakhs", 0)), status=ctr.get("status", "active"), start_date=sd, end_date=ed, payment_terms=str(ctr.get("payment_terms") or "Net 30"), valid_from=sd, ingested_at=now_iso, provenance_id=kp))

        deals: list[DealRecord] = []
        for di, dl in enumerate(raw_acc.get("deals") or [], start=1):
            if not isinstance(dl, dict) or not dl.get("title"):
                continue
            dp = _make_prov(f"Deal — {dl['title']}", f"Deal {dl['title']} stage={dl.get('stage', 'proposal')} INR {float(dl.get('amount_inr_lakhs', 0)):.1f}L.", valid_from=today)
            deals.append(DealRecord(id=str(dl.get("id") or f"deal-{acc_id}-{di}"), title=str(dl["title"]), stage=dl.get("stage", "proposal"), amount_inr_lakhs=float(dl.get("amount_inr_lakhs", 0)), expected_close=str(dl.get("expected_close") or today), valid_from=today, ingested_at=now_iso, provenance_id=dp))

        tickets: list[SupportTicketRecord] = []
        for ti, tk in enumerate(raw_acc.get("tickets") or [], start=1):
            if not isinstance(tk, dict) or not tk.get("ticket_ref"):
                continue
            op = str(tk.get("opened_at") or today)
            tp = _make_prov(f"Ticket {tk['ticket_ref']}", f"[{tk.get('severity', 'P2')}] {tk.get('summary', '')}", valid_from=op)
            tickets.append(SupportTicketRecord(id=str(tk.get("id") or f"tkt-{acc_id}-{ti}"), ticket_ref=str(tk["ticket_ref"]), severity=tk.get("severity", "P2"), status=tk.get("status", "open"), summary=str(tk.get("summary") or ""), opened_at=op, resolved_at=tk.get("resolved_at"), valid_from=op, ingested_at=now_iso, provenance_id=tp))

        bom_items: list[BomItemRecord] = []
        for bi, bm in enumerate(raw_acc.get("bom_items") or [], start=1):
            if not isinstance(bm, dict) or not bm.get("part_number"):
                continue
            bp = _make_prov(f"BOM — {bm['part_number']}", f"{bm.get('quantity', 1)}x {bm['part_number']} ({bm.get('lifecycle_status', 'ACTIVE')}).", valid_from=today)
            bom_items.append(BomItemRecord(id=str(bm.get("id") or f"bom-{acc_id}-{bi}"), part_number=str(bm["part_number"]), description=str(bm.get("description") or ""), quantity=max(1, int(bm.get("quantity", 1))), lifecycle_status=bm.get("lifecycle_status", "ACTIVE"), replacement_part=bm.get("replacement_part"), valid_from=today, ingested_at=now_iso, provenance_id=bp))

        tenders: list[TenderRecord] = []
        for ni, tn in enumerate(raw_acc.get("tenders") or [], start=1):
            if not isinstance(tn, dict) or not tn.get("reference_id"):
                continue
            pub = str(tn.get("published_at") or today)
            np = _make_prov(f"Tender {tn['reference_id']}", f"{tn.get('title', '')} ({tn.get('portal', 'GeM')}).", valid_from=pub)
            tenders.append(TenderRecord(id=str(tn.get("id") or f"tnd-{acc_id}-{ni}"), reference_id=str(tn["reference_id"]), portal=str(tn.get("portal") or "GeM"), title=str(tn.get("title") or ""), value_inr_lakhs=float(tn.get("value_inr_lakhs", 0)), status=tn.get("status", "active"), published_at=pub, valid_from=pub, ingested_at=now_iso, provenance_id=np))

        comms: list[CommunicationRecord] = []
        for mi, cm in enumerate(raw_acc.get("communications") or [], start=1):
            if not isinstance(cm, dict) or not cm.get("subject"):
                continue
            occ = str(cm.get("occurred_at") or now_iso)
            mp = _make_prov(f"{str(cm.get('channel', 'email')).title()} — {cm['subject']}", str(cm.get("excerpt") or ""), valid_from=occ[:10], ingested_at=occ)
            comms.append(CommunicationRecord(id=str(cm.get("id") or f"com-{acc_id}-{mi}"), channel=cm.get("channel", "email"), direction=cm.get("direction", "inbound"), subject=str(cm["subject"]), excerpt=str(cm.get("excerpt") or ""), occurred_at=occ, valid_from=occ[:10], ingested_at=occ, provenance_id=mp))

        timeline: list[TimelineEvent] = []
        for li, tl in enumerate(raw_acc.get("timeline") or [], start=1):
            if not isinstance(tl, dict) or not tl.get("title"):
                continue
            td = str(tl.get("date") or today)
            vu = tl.get("valid_until")
            lp = _make_prov(f"Timeline — {tl['title']}", str(tl.get("summary") or ""), valid_from=td, valid_until=vu)
            timeline.append(TimelineEvent(id=str(tl.get("id") or f"tl-{acc_id}-{li}"), date=td, category=tl.get("category", "Commercial"), title=str(tl["title"]), summary=str(tl.get("summary") or ""), epistemic=EpistemicKind.OBSERVED_FACT, provenance_id=lp, valid_from=td, valid_until=vu, ingested_at=now_iso))

        has_p1 = any(t.severity == "P1" and t.status == "open" for t in tickets)
        open_fire = next((t for t in tickets if t.severity in {"P1", "P2"} and t.status == "open"), None)
        acc_record = AccountRecord(
            id=acc_id,
            name=norm["name"],
            industry=norm["industry"],
            region=norm["region"],
            owner=norm["owner"],
            arr_inr_lakhs=norm["arr_inr_lakhs"],
            tenant_id=auth.tenant_id,
            territory=norm["territory"],
            hierarchy=HierarchyInfo(
                commercial_group=norm["commercial_group"],
                legal_entity=norm["name"],
                pan=norm["pan"] or "PENDING",
                cin=norm["cin"],
                gstin=norm["gstin"] or "PENDING",
                site_name=norm["site_name"],
            ),
            active_fire=ActiveFireInfo(
                has_fire=open_fire is not None,
                ticket_id=open_fire.ticket_ref if open_fire else None,
                severity="P1" if has_p1 else ("P2" if open_fire else None),
                summary=open_fire.summary if open_fire else None,
            ),
            contested_cluster=ContestedClusterInfo(is_contested=conflicts_here > 0, reason="Payment terms conflict detected during bundle import." if conflicts_here else None, resolution_version=1),
            coverage_checks=[CoverageCheck(source=bundle_src, state=CheckCoverageState.VERIFIED, checked_at=today)],
            claims=claims,
            stakeholders=stakeholders,
            graph_nodes=graph_nodes,
            graph_edges=graph_edges,
            timeline=timeline,
            provenance=prov_map,
            draft_outreach=DraftOutreach(subject=f"Account Alignment — {norm['name']}", body=f"Bundle-imported brief for {norm['name']}.", target_stakeholder_id=stakeholders[0].id if stakeholders else "none"),
            invoices=invoices,
            contracts=contracts,
            deals=deals,
            tickets=tickets,
            bom_items=bom_items,
            tenders=tenders,
            communications=comms,
            source_documents=source_docs,
        )

        if not dry_run:
            repo.upsert_account(acc_record, auth)
            if hasattr(repo, "save_source_document"):
                for doc in source_docs.values():
                    repo.save_source_document(doc, auth)
            created_ids.append(acc_id)

        total_nodes += len(graph_nodes)
        total_contacts += len(stakeholders)
        total_inv += len(invoices)
        total_ctr += len(contracts)
        total_deals += len(deals)
        total_tkts += len(tickets)
        total_boms += len(bom_items)
        total_tnds += len(tenders)
        total_comms += len(comms)
        total_edges += len(graph_edges)
        total_prov += len(prov_map)
        total_conflicts += conflicts_here

        previews.append(
            NormalizedCustomerPreview(
                source_record_id=norm["source_record_id"],
                name=norm["name"],
                canonical_name=norm["canonical_name"],
                pan=norm["pan"],
                gstin=norm["gstin"],
                cin=norm["cin"],
                state_code=norm["state_code"],
                match_decision="NEW_CLUSTER",
                matched_account_id=None,
                match_confidence=0.0,
                conflicts_detected=conflicts_here,
            )
        )

    return CustomerIngestionSummary(
        zero_mutations=dry_run,
        records_received=len(raw_accounts),
        records_accepted=len(previews),
        records_rejected=len(errors),
        new_accounts_created=len(previews),
        accounts_merged=0,
        possible_matches_queued=0,
        conflicts_flagged=total_conflicts,
        errors=errors,
        previews=previews,
        created_account_ids=created_ids,
        hierarchy_nodes_count=total_nodes,
        contacts_count=total_contacts,
        invoices_count=total_inv,
        contracts_count=total_ctr,
        deals_count=total_deals,
        tickets_count=total_tkts,
        bom_items_count=total_boms,
        tenders_count=total_tnds,
        communications_count=total_comms,
        edges_count=total_edges,
        provenance_count=total_prov,
        episodes_persisted=0 if dry_run else len(source_docs) + total_prov,
    )


def ingest_customer_content(
    *,
    repo: GraphRepository,
    auth: AuthContext,
    content: str,
    fmt: EpisodeFormat,
    source_system: str = "shadow_upload",
    dry_run: bool = False,
) -> CustomerIngestionSummary:
    """Parse, validate, normalize, resolve entities, detect conflicts, and persist customer records."""
    if fmt == "json":
        bundle = _try_parse_bundle(content)
        if bundle is not None:
            return _ingest_graph_bundle(
                bundle,
                repo=repo,
                auth=auth,
                source_system=source_system,
                dry_run=dry_run,
            )
    now = datetime.now(UTC)
    now_iso = now.isoformat()
    parsed = parse_shadow_content(
        content,
        fmt=fmt,
        tenant_id=auth.tenant_id,
        source_system=source_system,
        ingested_at=now,
    )

    errors: list[RecordValidationError] = [
        RecordValidationError(
            line_number=e.line_number,
            reason=e.reason,
            raw_excerpt=e.raw_excerpt,
        )
        for e in parsed.parse_errors
    ]

    matcher = EntityMatcher()
    existing_accounts = repo.list_accounts(auth)
    existing_er = [(_acc, _account_to_entity_record(_acc)) for _acc in existing_accounts]

    previews: list[NormalizedCustomerPreview] = []
    created_ids: list[str] = []
    merged_ids: list[str] = []
    new_count = 0
    merged_count = 0
    pm_count = 0
    conflict_count = 0

    for idx, episode in enumerate(parsed.episodes, start=1):
        norm, val_err = _validate_and_normalize_row(
            episode.raw_payload,
            line_number=idx,
            source_system=source_system,
            tenant_id=auth.tenant_id,
        )
        if val_err is not None or norm is None:
            if val_err is not None:
                errors.append(val_err)
            continue

        cand_xref = EntityRecord(
            xref_id=f"ingest:{episode.episode_id}",
            tenant_id=auth.tenant_id,
            source_system=source_system,
            source_record_id=norm["source_record_id"],
            episode_id=episode.episode_id,
            name=norm["name"],
            pan=norm["pan"],
            gstin=norm["gstin"],
            cin=norm["cin"],
            email=norm["email"],
            domain=extract_email_domain(norm["email"]) if norm["email"] else None,
            phone=norm["phone"],
            city=norm["city"],
            state_code=norm["state_code"],
            payment_terms=norm["payment_terms"],
            recorded_at=now_iso[:10],
        )

        best_acc: AccountRecord | None = None
        best_er: EntityRecord | None = None
        best_score = None
        for acc, acc_er in existing_er:
            score = matcher.score_pair(acc_er, cand_xref)
            if best_score is None or score.probability > best_score.probability:
                best_score = score
                best_acc = acc
                best_er = acc_er

        payload_hash = episode.payload_hash

        if best_score is not None and best_acc is not None and best_er is not None and best_score.decision == "AUTO_MERGE":
            merged_count += 1
            merged_ids.append(best_acc.id)
            _, _, field_conflicts = resolve_survivorship([best_er, cand_xref])
            conflicts_here = len(field_conflicts)
            if not dry_run:
                # Apply explicit incoming field updates and attach new GSTIN/provenance
                raw_payload = episode.raw_payload
                updated_nodes = list(best_acc.graph_nodes)
                updated_edges = list(best_acc.graph_edges)
                updated_claims = list(best_acc.claims)
                updated_prov = dict(best_acc.provenance)
                updated_stakeholders = list(best_acc.stakeholders)
                prov_id = f"prov-{uuid4().hex[:8]}"
                updated_prov[prov_id] = ProvenanceRecord(
                    id=prov_id,
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    connector=source_system,
                    source_label=f"{source_system} ({norm['source_record_id']})",
                    sha256_prefix=f"sha256:{payload_hash[:8]}",
                    valid_from=now_iso[:10],
                    ingested_at=now_iso,
                    excerpt=f"Merged record {norm['name']} (GSTIN={norm['gstin'] or 'N/A'})",
                    confidence=best_score.probability,
                )

                next_name = norm["name"] if raw_payload.get("name") or raw_payload.get("company_name") or raw_payload.get("legal_name") else best_acc.name
                next_industry = norm["industry"] if raw_payload.get("industry") else best_acc.industry
                next_owner = norm["owner"] if raw_payload.get("owner") else best_acc.owner
                has_location = bool(raw_payload.get("city") or raw_payload.get("region") or raw_payload.get("territory"))
                next_region = norm["region"] if has_location else best_acc.region
                next_territory = norm["territory"] if (raw_payload.get("territory") or norm["state_code"]) else best_acc.territory
                has_arr = any(k in raw_payload and raw_payload[k] is not None and raw_payload[k] != "" for k in ("arr_inr_lakhs", "arrInrLakhs", "arr"))
                next_arr = norm["arr_inr_lakhs"] if has_arr else best_acc.arr_inr_lakhs

                if has_arr:
                    arr_claim_idx = next(
                        (i for i, c in enumerate(updated_claims) if "annual recurring revenue" in c.label.lower() or "arr" in c.label.lower()),
                        None,
                    )
                    arr_claim = ClaimItem(
                        id=updated_claims[arr_claim_idx].id if arr_claim_idx is not None else f"claim-{uuid4().hex[:8]}",
                        label="Annual Recurring Revenue",
                        value=f"INR {next_arr:.1f} Lakhs",
                        category="commercial",
                        epistemic=EpistemicKind.OBSERVED_FACT,
                        stale_over_90d=False,
                        last_verified_at=now_iso[:10],
                        provenance_id=prov_id,
                    )
                    if arr_claim_idx is not None:
                        updated_claims[arr_claim_idx] = arr_claim
                    else:
                        updated_claims.append(arr_claim)

                if raw_payload.get("contact_name") or raw_payload.get("stakeholder_name") or norm["email"]:
                    existing_stk_idx = next(
                        (
                            i
                            for i, s in enumerate(updated_stakeholders)
                            if norm["email"] and s.email and s.email.lower() == norm["email"].lower()
                        ),
                        None,
                    )
                    new_stk = Stakeholder(
                        id=updated_stakeholders[existing_stk_idx].id if existing_stk_idx is not None else f"stk-{uuid4().hex[:8]}",
                        name=norm["contact_name"],
                        role=norm["contact_role"],
                        department="Commercial",
                        email=norm["email"] or (updated_stakeholders[existing_stk_idx].email if existing_stk_idx is not None else ""),
                        phone=norm["phone"] or (updated_stakeholders[existing_stk_idx].phone if existing_stk_idx is not None else None),
                        last_verified_at=now_iso[:10],
                        stale_over_90d=False,
                        suppressed=False,
                        consent_tag="DPDP Sec 3(c)(ii) B2B Legitimate",
                        provenance_id=prov_id,
                    )
                    if existing_stk_idx is not None:
                        updated_stakeholders[existing_stk_idx] = new_stk
                    else:
                        updated_stakeholders.append(new_stk)

                updated_nodes = [
                    n.model_copy(update={"label": next_name})
                    if n.tier == HierarchyTier.LEGAL_ENTITY and next_name != best_acc.name
                    else n
                    for n in updated_nodes
                ]
                next_hierarchy = best_acc.hierarchy.model_copy(
                    update={
                        "legal_entity": next_name,
                        "gstin": norm["gstin"] or best_acc.hierarchy.gstin,
                        "cin": norm["cin"] or best_acc.hierarchy.cin,
                    }
                )
                if norm["gstin"] and not any(n.statutory_id == norm["gstin"] for n in updated_nodes):
                    tax_id = f"{best_acc.id}-tax-{norm['gstin'][:2]}"
                    legal_node = next((n for n in updated_nodes if n.tier == HierarchyTier.LEGAL_ENTITY), None)
                    updated_nodes.append(
                        GraphNodeData(
                            id=tax_id,
                            label=f"{norm['city']} Tax Unit ({norm['gstin'][:2]})",
                            tier=HierarchyTier.TAX_UNIT,
                            statutory_id=norm["gstin"],
                            state_code=norm["gstin"][:2],
                            hop=1,
                            relationship="Registered GSTIN (Merged)",
                            provenance_id=prov_id,
                            valid_from=now_iso[:10],
                            ingested_at=now_iso,
                            tenant_id=auth.tenant_id,
                            territory=best_acc.territory,
                        )
                    )
                    if legal_node:
                        updated_edges.append(
                            GraphEdgeData(
                                id=f"e-{uuid4().hex[:6]}",
                                source=legal_node.id,
                                target=tax_id,
                                label="REGISTERED_GSTIN",
                                epistemic=EpistemicKind.OBSERVED_FACT,
                                provenance_id=prov_id,
                                valid_from=now_iso[:10],
                                ingested_at=now_iso,
                            )
                        )
                if norm["payment_terms"]:
                    existing_pt = next((c for c in updated_claims if "payment" in c.label.lower()), None)
                    if existing_pt and existing_pt.value.lower() != norm["payment_terms"].lower():
                        conflicts_here += 1
                        updated_prov[prov_id] = updated_prov[prov_id].model_copy(
                            update={
                                "conflict_with": ProvenanceConflict(
                                    source_label=source_system,
                                    value=norm["payment_terms"],
                                    ingested_at=now_iso,
                                    excerpt=f"Incoming {norm['payment_terms']} conflicts with {existing_pt.value}",
                                )
                            }
                        )
                        repo.create_flag(
                            FlaggedIssue(
                                id=f"flag-{uuid4().hex[:8]}",
                                account_id=best_acc.id,
                                account_name=best_acc.name,
                                claim_label="Payment Terms Conflict",
                                note=f"Incoming {norm['payment_terms']} ({source_system}) vs existing {existing_pt.value}.",
                                reported_by="ER Conflict Detector",
                                reported_at=now_iso[:10],
                                status="open",
                            ),
                            auth,
                        )
                for fc in field_conflicts:
                    repo.create_flag(
                        FlaggedIssue(
                            id=f"flag-{uuid4().hex[:8]}",
                            account_id=best_acc.id,
                            account_name=best_acc.name,
                            claim_label=f"Field Conflict: {fc.field_name}",
                            note=f"{fc.winning_source} ({fc.winning_value}) vs {fc.losing_source} ({fc.losing_value})",
                            reported_by="ER Conflict Detector",
                            reported_at=now_iso[:10],
                            status="open",
                        ),
                        auth,
                    )
                updated_acc = best_acc.model_copy(
                    update={
                        "name": next_name,
                        "industry": next_industry,
                        "region": next_region,
                        "territory": next_territory,
                        "owner": next_owner,
                        "arr_inr_lakhs": next_arr,
                        "hierarchy": next_hierarchy,
                        "stakeholders": updated_stakeholders,
                        "graph_nodes": updated_nodes,
                        "graph_edges": updated_edges,
                        "claims": updated_claims,
                        "provenance": updated_prov,
                        "contested_cluster": best_acc.contested_cluster.model_copy(
                            update={"resolution_version": best_acc.contested_cluster.resolution_version + 1}
                        ),
                    }
                )
                repo.upsert_account(updated_acc, auth)
                for idx_acc, (ea, _) in enumerate(existing_er):
                    if ea.id == updated_acc.id:
                        existing_accounts[idx_acc] = updated_acc
                        existing_er[idx_acc] = (updated_acc, _account_to_entity_record(updated_acc))
                        break
            conflict_count += conflicts_here
            previews.append(
                NormalizedCustomerPreview(
                    source_record_id=norm["source_record_id"],
                    name=norm["name"],
                    canonical_name=norm["canonical_name"],
                    pan=norm["pan"],
                    gstin=norm["gstin"],
                    cin=norm["cin"],
                    state_code=norm["state_code"],
                    match_decision="AUTO_MERGE",
                    matched_account_id=best_acc.id,
                    match_confidence=round(best_score.probability, 3),
                    conflicts_detected=conflicts_here,
                )
            )
            continue

        if best_score is not None and best_acc is not None and best_score.decision == "POSSIBLE_MATCH":
            pm_count += 1
            new_count += 1
            reason_str = "; ".join(best_score.reasons) or "Fuzzy entity similarity"
            if not dry_run:
                new_acc = _build_account_from_normalized(
                    norm,
                    payload_hash=payload_hash,
                    now_iso=now_iso,
                    is_contested=True,
                    contested_reason=f"Possible match with {best_acc.name} ({best_score.probability:.0%})",
                )
                if any(a.id == new_acc.id for a in existing_accounts):
                    new_acc = new_acc.model_copy(update={"id": f"{new_acc.id}-{uuid4().hex[:4]}"})
                repo.upsert_account(new_acc, auth)
                existing_accounts.append(new_acc)
                existing_er.append((new_acc, _account_to_entity_record(new_acc)))
                created_ids.append(new_acc.id)

                pm_case = PossibleMatchCase(
                    id=f"pm-{uuid4().hex[:8]}",
                    confidence=round(best_score.probability, 3),
                    reason=reason_str,
                    shared_email_warning=(
                        f"Blocked auto-merge: '{best_score.shared_email_blocked}' is on shared-email blacklist."
                        if best_score.shared_email_blocked
                        else None
                    ),
                    left=PossibleMatchSide(
                        account_id=best_acc.id,
                        name=best_acc.name,
                        source="Knowledge Graph",
                        pan=best_acc.hierarchy.pan,
                        gstin=best_acc.hierarchy.gstin,
                        city=best_acc.region,
                        email=best_acc.stakeholders[0].email if best_acc.stakeholders else "N/A",
                    ),
                    right=PossibleMatchSide(
                        account_id=new_acc.id,
                        name=new_acc.name,
                        source=source_system,
                        pan=new_acc.hierarchy.pan,
                        gstin=new_acc.hierarchy.gstin,
                        city=norm["city"],
                        email=norm["email"] or "N/A",
                    ),
                    survivorship_winner="left",
                    status="pending",
                )
                repo.upsert_match(pm_case, auth)
            previews.append(
                NormalizedCustomerPreview(
                    source_record_id=norm["source_record_id"],
                    name=norm["name"],
                    canonical_name=norm["canonical_name"],
                    pan=norm["pan"],
                    gstin=norm["gstin"],
                    cin=norm["cin"],
                    state_code=norm["state_code"],
                    match_decision="POSSIBLE_MATCH",
                    matched_account_id=best_acc.id,
                    match_confidence=round(best_score.probability, 3),
                    conflicts_detected=0,
                )
            )
            continue

        # NO_MATCH -> create fresh AccountRecord + 4-tier graph
        new_count += 1
        if not dry_run:
            new_acc = _build_account_from_normalized(
                norm,
                payload_hash=payload_hash,
                now_iso=now_iso,
            )
            if any(a.id == new_acc.id for a in existing_accounts):
                new_acc = new_acc.model_copy(update={"id": f"{new_acc.id}-{uuid4().hex[:4]}"})
            repo.upsert_account(new_acc, auth)
            existing_accounts.append(new_acc)
            existing_er.append((new_acc, _account_to_entity_record(new_acc)))
            created_ids.append(new_acc.id)
        previews.append(
            NormalizedCustomerPreview(
                source_record_id=norm["source_record_id"],
                name=norm["name"],
                canonical_name=norm["canonical_name"],
                pan=norm["pan"],
                gstin=norm["gstin"],
                cin=norm["cin"],
                state_code=norm["state_code"],
                match_decision="NEW_CLUSTER",
                matched_account_id=None,
                match_confidence=0.0,
                conflicts_detected=0,
            )
        )

    return CustomerIngestionSummary(
        zero_mutations=dry_run,
        records_received=len(parsed.episodes) + len(parsed.parse_errors),
        records_accepted=len(previews),
        records_rejected=len(errors),
        new_accounts_created=new_count,
        accounts_merged=merged_count,
        possible_matches_queued=pm_count,
        conflicts_flagged=conflict_count,
        errors=errors,
        previews=previews,
        created_account_ids=created_ids,
        merged_account_ids=merged_ids,
    )
