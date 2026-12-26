"""India DPDP Act 2023 / Rules 2025 & GDPR Art. 17 compliance workflows."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import uuid4

from app.compliance.suppression import IdentifierType, UnifiedSuppressionStore, hash_identifier

# Eighth Schedule of the Constitution of India (22 Scheduled Languages)
DPDP_SCHEDULED_LANGUAGES: dict[str, str] = {
    "as": "Assamese",
    "bn": "Bengali",
    "brx": "Bodo",
    "doi": "Dogri",
    "gu": "Gujarati",
    "hi": "Hindi",
    "kn": "Kannada",
    "ks": "Kashmiri",
    "kok": "Konkani",
    "mai": "Maithili",
    "ml": "Malayalam",
    "mni": "Manipuri",
    "mr": "Marathi",
    "ne": "Nepali",
    "or": "Odia",
    "pa": "Punjabi",
    "sa": "Sanskrit",
    "sat": "Santali",
    "sd": "Sindhi",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
}

SUPPORTED_NOTICE_LANGUAGES = frozenset(DPDP_SCHEDULED_LANGUAGES.keys()) | {"en"}

GRIEVANCE_SLA_DAYS = 90
PRE_ERASURE_NOTICE_HOURS = 48

LawfulBasis = Literal["consent", "legitimate_interest", "section_3c_ii_publicly_available"]


class ComplianceViolationError(Exception):
    """Raised when an operation violates DPDP/GDPR invariants."""


def classify_dpdp_basis(
    *,
    is_publicly_available_by_data_principal: bool,
    has_explicit_consent: bool,
) -> LawfulBasis:
    """Tag DPDP Section 3(c)(ii) exclusion for data made publicly available by the Data Principal."""
    if is_publicly_available_by_data_principal:
        return "section_3c_ii_publicly_available"
    if has_explicit_consent:
        return "consent"
    return "legitimate_interest"


@dataclass(frozen=True, slots=True)
class DPDPNoticeMetadata:
    notice_id: str
    tenant_id: str
    version: str
    language_code: str
    section_3c_ii_exempt: bool
    notice_text_sha256: str
    published_at: datetime


@dataclass
class DPDPNoticeRegistry:
    """Manages versioned DPDP notices across English + all 22 scheduled Indian languages."""

    notices: dict[tuple[str, str, str], DPDPNoticeMetadata] = field(default_factory=dict)

    def register_notice(
        self,
        *,
        tenant_id: str,
        version: str,
        language_code: str,
        notice_text: str,
        section_3c_ii_exempt: bool = False,
    ) -> DPDPNoticeMetadata:
        lang = language_code.strip().lower()
        if lang not in SUPPORTED_NOTICE_LANGUAGES:
            raise ComplianceViolationError(
                f"Unsupported DPDP notice language '{language_code}'. "
                f"Must be 'en' or one of the 22 Eighth Schedule languages."
            )
        digest = hashlib.sha256(notice_text.encode("utf-8")).hexdigest()
        meta = DPDPNoticeMetadata(
            notice_id=str(uuid4()),
            tenant_id=tenant_id,
            version=version,
            language_code=lang,
            section_3c_ii_exempt=section_3c_ii_exempt,
            notice_text_sha256=digest,
            published_at=datetime.now(timezone.utc),
        )
        self.notices[(tenant_id, version, lang)] = meta
        return meta

    def get_notice(self, tenant_id: str, version: str, language_code: str) -> DPDPNoticeMetadata | None:
        return self.notices.get((tenant_id, version, language_code.strip().lower()))


@dataclass
class GrievanceTicket:
    grievance_id: str
    tenant_id: str
    principal_hash: str
    request_type: Literal["access", "correction", "erasure", "withdrawal", "grievance"]
    status: Literal["open", "in_review", "resolved", "rejected"]
    submitted_at: datetime
    due_at: datetime
    resolved_at: datetime | None = None


@dataclass
class GrievanceWorkflow:
    """Enforces DPDP 90-day maximum grievance redressal SLA."""

    tickets: dict[str, GrievanceTicket] = field(default_factory=dict)

    def submit(
        self,
        *,
        tenant_id: str,
        principal_identifier: str,
        identifier_type: IdentifierType,
        request_type: Literal["access", "correction", "erasure", "withdrawal", "grievance"],
        submitted_at: datetime | None = None,
    ) -> GrievanceTicket:
        now = submitted_at or datetime.now(timezone.utc)
        ticket = GrievanceTicket(
            grievance_id=str(uuid4()),
            tenant_id=tenant_id,
            principal_hash=hash_identifier(principal_identifier, identifier_type),
            request_type=request_type,
            status="open",
            submitted_at=now,
            due_at=now + timedelta(days=GRIEVANCE_SLA_DAYS),
        )
        self.tickets[ticket.grievance_id] = ticket
        return ticket

    def resolve(self, grievance_id: str, *, resolved_at: datetime | None = None) -> GrievanceTicket:
        ticket = self.tickets[grievance_id]
        ticket.status = "resolved"
        ticket.resolved_at = resolved_at or datetime.now(timezone.utc)
        return ticket

    def list_overdue(self, *, as_of: datetime | None = None) -> list[GrievanceTicket]:
        now = as_of or datetime.now(timezone.utc)
        return [
            t
            for t in self.tickets.values()
            if t.status in {"open", "in_review"} and now > t.due_at
        ]


@dataclass
class ErasureJob:
    erasure_job_id: str
    tenant_id: str
    principal_hash: str
    identifier_type: IdentifierType
    status: Literal["scheduled_notice", "completed", "cancelled"]
    notice_sent_at: datetime
    execute_after: datetime
    completed_at: datetime | None = None


@dataclass
class ErasureWorkflow:
    """Enforces 48-hour pre-erasure notice and writes hashed suppression tombstones on completion."""

    jobs: dict[str, ErasureJob] = field(default_factory=dict)

    def schedule_erasure(
        self,
        *,
        tenant_id: str,
        principal_identifier: str,
        identifier_type: IdentifierType,
        notice_sent_at: datetime | None = None,
    ) -> ErasureJob:
        sent = notice_sent_at or datetime.now(timezone.utc)
        job = ErasureJob(
            erasure_job_id=str(uuid4()),
            tenant_id=tenant_id,
            principal_hash=hash_identifier(principal_identifier, identifier_type),
            identifier_type=identifier_type,
            status="scheduled_notice",
            notice_sent_at=sent,
            execute_after=sent + timedelta(hours=PRE_ERASURE_NOTICE_HOURS),
        )
        self.jobs[job.erasure_job_id] = job
        return job

    def execute_erasure(
        self,
        job_id: str,
        *,
        principal_identifier: str,
        suppression_store: UnifiedSuppressionStore,
        active_contacts: dict[str, dict[str, object]],
        now: datetime | None = None,
    ) -> ErasureJob:
        job = self.jobs[job_id]
        current_time = now or datetime.now(timezone.utc)
        if current_time < job.execute_after:
            raise ComplianceViolationError(
                f"Cannot execute erasure before 48-hour pre-erasure notice window "
                f"elapses at {job.execute_after.isoformat()}."
            )

        # Purge / pseudonymize active PII records matching principal_hash
        for contact_id, record in active_contacts.items():
            raw_val = record.get("primary_email") or record.get("primary_phone") or ""
            if isinstance(raw_val, str) and raw_val:
                if hash_identifier(raw_val, job.identifier_type) == job.principal_hash:
                    record["canonical_name"] = f"[ERASED:{contact_id[:8]}]"
                    record["primary_email"] = None
                    record["primary_phone"] = None
                    record["erased_at"] = current_time.isoformat()

        # Persist hashed suppression tombstone so future re-ingestion is blocked
        suppression_store.add_tombstone(
            tenant_id=job.tenant_id,
            identifier=principal_identifier,
            identifier_type=job.identifier_type,
            reason="dpdp_gdpr_erasure",
        )
        job.status = "completed"
        job.completed_at = current_time
        return job


@dataclass(frozen=True, slots=True)
class MinorStudentRecord:
    record_id: str
    tenant_id: str
    institution_name: str
    parental_consent_verified: bool
    consent_receipt_hash: str
    behavioral_tracking_blocked: bool = True


class MinorStudentPartitionGuard:
    """Strictly partitions B2C minor/student accounts out of B2B profiling graphs (ADR-0009)."""

    def __init__(self) -> None:
        self._isolated_records: list[MinorStudentRecord] = []

    def admit_to_b2b_graph(self, *, is_minor_or_school_student: bool) -> None:
        if is_minor_or_school_student:
            raise ComplianceViolationError(
                "B2C minor/student records are strictly barred from B2B profiling graphs."
            )

    def store_isolated_minor_record(
        self,
        *,
        tenant_id: str,
        institution_name: str,
        parental_consent_verified: bool,
        consent_receipt_text: str,
    ) -> MinorStudentRecord:
        if not parental_consent_verified or not consent_receipt_text.strip():
            raise ComplianceViolationError(
                "Verifiable parental consent and receipt are required for minor/student records."
            )
        rec = MinorStudentRecord(
            record_id=str(uuid4()),
            tenant_id=tenant_id,
            institution_name=institution_name,
            parental_consent_verified=True,
            consent_receipt_hash=hashlib.sha256(consent_receipt_text.encode("utf-8")).hexdigest(),
            behavioral_tracking_blocked=True,
        )
        self._isolated_records.append(rec)
        return rec
