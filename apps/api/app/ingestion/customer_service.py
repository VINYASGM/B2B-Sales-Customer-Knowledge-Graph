"""End-to-end customer ingestion, normalization, ER matching, conflict detection, and graph generation."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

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
    CamelModel,
    CheckCoverageState,
    ClaimItem,
    ContestedClusterInfo,
    CoverageCheck,
    DraftOutreach,
    EpistemicKind,
    FlaggedIssue,
    GraphEdgeData,
    GraphNodeData,
    GraphRepository,
    HierarchyInfo,
    HierarchyTier,
    PossibleMatchCase,
    PossibleMatchSide,
    ProvenanceConflict,
    ProvenanceRecord,
    Stakeholder,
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
    merged_account_ids: list[str] = []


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
    row: dict[str, Any],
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
    prov_id = f"prov-{uuid4().hex[:8]}"
    pan_display = norm["pan"] or "PENDING"
    gstin_display = norm["gstin"] or "PENDING"
    state_code = norm["state_code"]

    prov = ProvenanceRecord(
        id=prov_id,
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector=norm["source_system"],
        source_label=f"{norm['source_system']} ({norm['source_record_id']})",
        sha256_prefix=f"sha256:{payload_hash[:8]}",
        valid_from=today,
        ingested_at=now_iso,
        excerpt=f"Ingested {norm['name']} | PAN={pan_display} | GSTIN={gstin_display}",
        confidence=0.98,
    )

    claims: list[ClaimItem] = [
        ClaimItem(
            id=f"claim-{uuid4().hex[:8]}",
            label="Statutory Registration",
            value=f"PAN {pan_display} · GSTIN {gstin_display}",
            category="statutory",
            epistemic=EpistemicKind.OBSERVED_FACT,
            stale_over_90d=False,
            last_verified_at=today,
            provenance_id=prov_id,
        )
    ]
    if norm["arr_inr_lakhs"] > 0:
        claims.append(
            ClaimItem(
                id=f"claim-{uuid4().hex[:8]}",
                label="Annual Recurring Revenue",
                value=f"INR {norm['arr_inr_lakhs']:.1f} Lakhs",
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at=today,
                provenance_id=prov_id,
            )
        )
    if norm["payment_terms"]:
        claims.append(
            ClaimItem(
                id=f"claim-{uuid4().hex[:8]}",
                label="Payment Terms",
                value=norm["payment_terms"],
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at=today,
                provenance_id=prov_id,
            )
        )

    stakeholders: list[Stakeholder] = []
    if norm["email"]:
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
            provenance_id=prov_id,
        )
        stakeholders = tag_contact_staleness([stk], reference_date=today)

    group_id = f"{account_id}-group"
    legal_id = f"{account_id}-legal"
    tax_id = f"{account_id}-tax"
    site_id = f"{account_id}-site"

    graph_nodes = [
        GraphNodeData(
            id=group_id,
            label=norm["commercial_group"],
            tier=HierarchyTier.COMMERCIAL_GROUP,
            hop=1,
            relationship="Parent Commercial Group",
            provenance_id=prov_id,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=legal_id,
            label=norm["name"],
            tier=HierarchyTier.LEGAL_ENTITY,
            statutory_id=norm["pan"],
            state_code=state_code,
            hop=0,
            relationship="Focal Legal Entity",
            contested=is_contested,
            provenance_id=prov_id,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=tax_id,
            label=f"Tax Unit ({state_code or 'IN'})",
            tier=HierarchyTier.TAX_UNIT,
            statutory_id=norm["gstin"],
            state_code=state_code,
            hop=1,
            relationship="Registered GSTIN",
            provenance_id=prov_id,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
        GraphNodeData(
            id=site_id,
            label=norm["site_name"],
            tier=HierarchyTier.SITE_OR_LAB,
            hop=2,
            relationship="Primary Operations Site",
            provenance_id=prov_id,
            tenant_id=norm["tenant_id"],
            territory=norm["territory"],
        ),
    ]

    graph_edges = [
        GraphEdgeData(
            id=f"e-{uuid4().hex[:6]}",
            source=group_id,
            target=legal_id,
            label="OWNS_ENTITY",
            epistemic=EpistemicKind.OBSERVED_FACT,
        ),
        GraphEdgeData(
            id=f"e-{uuid4().hex[:6]}",
            source=legal_id,
            target=tax_id,
            label="REGISTERED_GSTIN",
            epistemic=EpistemicKind.OBSERVED_FACT,
        ),
        GraphEdgeData(
            id=f"e-{uuid4().hex[:6]}",
            source=tax_id,
            target=site_id,
            label="OPERATES_SITE",
            epistemic=EpistemicKind.OBSERVED_FACT,
        ),
    ]

    timeline = [
        TimelineEvent(
            id=f"tl-{uuid4().hex[:8]}",
            date=today,
            category="Statutory",
            title=f"Ingested via {norm['source_system']}",
            summary=f"Normalized PAN={pan_display}, GSTIN={gstin_display}",
            epistemic=EpistemicKind.OBSERVED_FACT,
            provenance_id=prov_id,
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
                source=norm["source_system"],
                state=CheckCoverageState.VERIFIED,
                checked_at=today,
            )
        ],
        claims=claims,
        stakeholders=stakeholders,
        graph_nodes=graph_nodes,
        graph_edges=graph_edges,
        timeline=timeline,
        provenance={prov_id: prov},
        draft_outreach=DraftOutreach(
            subject=f"Introduction & Account Alignment — {norm['name']}",
            body=f"Sharing verified technical & commercial brief for {norm['name']}.",
            target_stakeholder_id=stakeholders[0].id if stakeholders else "none",
        ),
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
    now = datetime.now(timezone.utc)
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

        payload_hash = hashlib.sha256(episode.raw_payload_json().encode("utf-8")).hexdigest() if hasattr(episode, "raw_payload_json") else episode.payload_hash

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
                        email=norm["email"] or (updated_stakeholders[existing_stk_idx].email if existing_stk_idx is not None else None),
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
                for idx_acc, (ea, _) in enumerate(existing_accounts and existing_er):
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
