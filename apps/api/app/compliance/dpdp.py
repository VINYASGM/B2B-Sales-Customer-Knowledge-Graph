"""India DPDP Act 2023 / Rules 2025 & GDPR Art. 17 compliance workflows."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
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
            published_at=datetime.now(UTC),
        )
        self.notices[(tenant_id, version, lang)] = meta
        return meta

    def get_notice(self, tenant_id: str, version: str, language_code: str) -> DPDPNoticeMetadata | None:
        return self.notices.get((tenant_id, version, language_code.strip().lower()))

    def list_notices(self, tenant_id: str) -> list[DPDPNoticeMetadata]:
        return [n for n in self.notices.values() if n.tenant_id == tenant_id]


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
        now = submitted_at or datetime.now(UTC)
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
        ticket.resolved_at = resolved_at or datetime.now(UTC)
        return ticket

    def list_overdue(self, *, as_of: datetime | None = None) -> list[GrievanceTicket]:
        now = as_of or datetime.now(UTC)
        return [
            t
            for t in self.tickets.values()
            if t.status in {"open", "in_review"} and now > t.due_at
        ]

    def list_for_tenant(self, tenant_id: str, *, overdue_only: bool = False) -> list[GrievanceTicket]:
        now = datetime.now(UTC)
        return [
            t
            for t in self.tickets.values()
            if t.tenant_id == tenant_id
            and (not overdue_only or (t.status in {"open", "in_review"} and now > t.due_at))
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
        sent = notice_sent_at or datetime.now(UTC)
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
        current_time = now or datetime.now(UTC)
        if current_time < job.execute_after:
            raise ComplianceViolationError(
                f"Cannot execute erasure before 48-hour pre-erasure notice window "
                f"elapses at {job.execute_after.isoformat()}."
            )

        # Purge / pseudonymize active PII records matching principal_hash
        for contact_id, record in active_contacts.items():
            raw_val = record.get("primary_email") or record.get("primary_phone") or ""
            if (
                isinstance(raw_val, str)
                and raw_val
                and hash_identifier(raw_val, job.identifier_type) == job.principal_hash
            ):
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

    def list_for_tenant(self, tenant_id: str) -> list[ErasureJob]:
        return sorted(
            (j for j in self.jobs.values() if j.tenant_id == tenant_id),
            key=lambda j: j.notice_sent_at,
            reverse=True,
        )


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


class PostgresDPDPStore:
    """PostgreSQL 17 RLS-scoped store for DPDP notices, grievances, and erasure jobs."""

    def __init__(self, *, engine: object | None = None, database_url: str | None = None) -> None:
        if engine is not None:
            self._engine = engine
        else:
            from sqlalchemy import create_engine

            from app.core.config import get_settings

            self._engine = create_engine(database_url or get_settings().database_url, pool_pre_ping=True)

    @staticmethod
    def _bind_tenant(conn: object, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(  # type: ignore[attr-defined]
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def register_notice(
        self,
        *,
        tenant_id: str,
        version: str,
        language_code: str,
        notice_text: str,
        section_3c_ii_exempt: bool = False,
    ) -> DPDPNoticeMetadata:
        from sqlalchemy import text

        lang = language_code.strip().lower()
        if lang not in SUPPORTED_NOTICE_LANGUAGES:
            raise ComplianceViolationError(
                f"Unsupported DPDP notice language '{language_code}'. "
                f"Must be 'en' or one of the 22 Eighth Schedule languages."
            )
        now = datetime.now(UTC)
        digest = hashlib.sha256(notice_text.encode("utf-8")).hexdigest()
        meta = DPDPNoticeMetadata(
            notice_id=str(uuid4()),
            tenant_id=tenant_id,
            version=version,
            language_code=lang,
            section_3c_ii_exempt=section_3c_ii_exempt,
            notice_text_sha256=digest,
            published_at=now,
        )
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO dpdp_notices
                        (notice_id, tenant_id, version, language_code, section_3c_ii_exempt, notice_text_sha256, published_at)
                    VALUES
                        (CAST(:notice_id AS uuid), :tenant_id, :version, :language_code, :exempt, :digest, :published_at)
                    ON CONFLICT (tenant_id, version, language_code) DO UPDATE SET
                        section_3c_ii_exempt = EXCLUDED.section_3c_ii_exempt,
                        notice_text_sha256 = EXCLUDED.notice_text_sha256,
                        published_at = EXCLUDED.published_at
                    """
                ),
                {
                    "notice_id": meta.notice_id,
                    "tenant_id": tenant_id,
                    "version": version,
                    "language_code": lang,
                    "exempt": section_3c_ii_exempt,
                    "digest": digest,
                    "published_at": now,
                },
            )
        return meta

    def list_notices(self, tenant_id: str) -> list[DPDPNoticeMetadata]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    "SELECT notice_id, tenant_id, version, language_code, section_3c_ii_exempt, "
                    "notice_text_sha256, published_at FROM dpdp_notices WHERE tenant_id = :tenant_id "
                    "ORDER BY published_at DESC"
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return [
            DPDPNoticeMetadata(
                notice_id=str(r[0]),
                tenant_id=str(r[1]),
                version=str(r[2]),
                language_code=str(r[3]),
                section_3c_ii_exempt=bool(r[4]),
                notice_text_sha256=str(r[5]),
                published_at=r[6],
            )
            for r in rows
        ]

    def submit_grievance(
        self,
        *,
        tenant_id: str,
        principal_identifier: str,
        identifier_type: IdentifierType,
        request_type: Literal["access", "correction", "erasure", "withdrawal", "grievance"],
        submitted_at: datetime | None = None,
    ) -> GrievanceTicket:
        from sqlalchemy import text

        now = submitted_at or datetime.now(UTC)
        due = now + timedelta(days=GRIEVANCE_SLA_DAYS)
        ticket = GrievanceTicket(
            grievance_id=str(uuid4()),
            tenant_id=tenant_id,
            principal_hash=hash_identifier(principal_identifier, identifier_type),
            request_type=request_type,
            status="open",
            submitted_at=now,
            due_at=due,
        )
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO grievance_requests
                        (grievance_id, tenant_id, principal_hash, request_type, status, submitted_at, due_at)
                    VALUES
                        (CAST(:gid AS uuid), :tenant_id, :principal_hash, :request_type, 'open', :submitted_at, :due_at)
                    """
                ),
                {
                    "gid": ticket.grievance_id,
                    "tenant_id": tenant_id,
                    "principal_hash": ticket.principal_hash,
                    "request_type": request_type,
                    "submitted_at": now,
                    "due_at": due,
                },
            )
        return ticket

    def list_grievances(self, tenant_id: str, *, overdue_only: bool = False) -> list[GrievanceTicket]:
        from sqlalchemy import text

        query = (
            "SELECT grievance_id, tenant_id, principal_hash, request_type, status, submitted_at, due_at, resolved_at "
            "FROM grievance_requests WHERE tenant_id = :tenant_id"
        )
        if overdue_only:
            query += " AND status IN ('open', 'in_review') AND due_at < now()"
        query += " ORDER BY submitted_at DESC"
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(text(query), {"tenant_id": tenant_id}).fetchall()
        return [
            GrievanceTicket(
                grievance_id=str(r[0]),
                tenant_id=str(r[1]),
                principal_hash=str(r[2]),
                request_type=r[3],
                status=r[4],
                submitted_at=r[5],
                due_at=r[6],
                resolved_at=r[7],
            )
            for r in rows
        ]

    def resolve_grievance(self, tenant_id: str, grievance_id: str) -> GrievanceTicket | None:
        from sqlalchemy import text

        now = datetime.now(UTC)
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    UPDATE grievance_requests
                    SET status = 'resolved', resolved_at = :resolved_at
                    WHERE tenant_id = :tenant_id AND grievance_id = CAST(:gid AS uuid)
                    RETURNING grievance_id, tenant_id, principal_hash, request_type, status, submitted_at, due_at, resolved_at
                    """
                ),
                {"tenant_id": tenant_id, "gid": grievance_id, "resolved_at": now},
            ).fetchone()
        if row is None:
            return None
        return GrievanceTicket(
            grievance_id=str(row[0]),
            tenant_id=str(row[1]),
            principal_hash=str(row[2]),
            request_type=row[3],
            status=row[4],
            submitted_at=row[5],
            due_at=row[6],
            resolved_at=row[7],
        )

    def schedule_erasure(
        self,
        *,
        tenant_id: str,
        principal_identifier: str,
        identifier_type: IdentifierType,
        notice_sent_at: datetime | None = None,
    ) -> ErasureJob:
        from sqlalchemy import text

        sent = notice_sent_at or datetime.now(UTC)
        execute_after = sent + timedelta(hours=PRE_ERASURE_NOTICE_HOURS)
        job = ErasureJob(
            erasure_job_id=str(uuid4()),
            tenant_id=tenant_id,
            principal_hash=hash_identifier(principal_identifier, identifier_type),
            identifier_type=identifier_type,
            status="scheduled_notice",
            notice_sent_at=sent,
            execute_after=execute_after,
        )
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO erasure_jobs
                        (erasure_job_id, tenant_id, principal_hash, identifier_type, status, notice_sent_at, execute_after)
                    VALUES
                        (CAST(:job_id AS uuid), :tenant_id, :principal_hash, :identifier_type, 'scheduled_notice', :notice_sent_at, :execute_after)
                    """
                ),
                {
                    "job_id": job.erasure_job_id,
                    "tenant_id": tenant_id,
                    "principal_hash": job.principal_hash,
                    "identifier_type": identifier_type,
                    "notice_sent_at": sent,
                    "execute_after": execute_after,
                },
            )
        return job

    def execute_erasure(
        self,
        *,
        tenant_id: str,
        job_id: str,
        principal_identifier: str,
        suppression_store: object,
        now: datetime | None = None,
    ) -> ErasureJob | None:
        from sqlalchemy import text

        from app.compliance.suppression import PostgresSuppressionStore

        current = now or datetime.now(UTC)
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    "SELECT erasure_job_id, tenant_id, principal_hash, identifier_type, status, "
                    "notice_sent_at, execute_after, completed_at FROM erasure_jobs "
                    "WHERE tenant_id = :tenant_id AND erasure_job_id = CAST(:job_id AS uuid)"
                ),
                {"tenant_id": tenant_id, "job_id": job_id},
            ).fetchone()
            if row is None:
                return None
            if current < row[6]:
                raise ComplianceViolationError(
                    f"Cannot execute erasure before 48-hour pre-erasure notice window "
                    f"elapses at {row[6].isoformat()}."
                )
            principal_hash = str(row[2])
            id_type = row[3]
            if hash_identifier(principal_identifier, id_type) != principal_hash:
                raise ComplianceViolationError(
                    "Provided principal identifier does not match erasure job hash."
                )

            # 1. Mark job completed
            conn.execute(
                text(
                    "UPDATE erasure_jobs SET status = 'completed', completed_at = :now "
                    "WHERE tenant_id = :tenant_id AND erasure_job_id = CAST(:job_id AS uuid)"
                ),
                {"tenant_id": tenant_id, "job_id": job_id, "now": current},
            )

            # 2. Insert suppression tombstone inside the same tenant-scoped transaction
            conn.execute(
                text(
                    """
                    INSERT INTO suppression_tombstones (tenant_id, identifier_hash, identifier_type, reason, erased_at)
                    VALUES (:tenant_id, :identifier_hash, :identifier_type, :reason, :erased_at)
                    ON CONFLICT (tenant_id, identifier_hash, identifier_type) DO NOTHING
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "identifier_hash": principal_hash,
                    "identifier_type": id_type,
                    "reason": "dpdp_gdpr_erasure",
                    "erased_at": current,
                },
            )

            # 3. Pseudonymize matching rows in contacts
            contact_rows = conn.execute(
                text(
                    "SELECT contact_id, primary_email, primary_phone FROM contacts "
                    "WHERE tenant_id = :tenant_id AND erased_at IS NULL"
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
            for c_row in contact_rows:
                contact_id = str(c_row[0])
                candidate = c_row[1] if id_type == "email" else (c_row[2] if id_type == "phone" else None)
                if (
                    isinstance(candidate, str)
                    and candidate
                    and hash_identifier(candidate, id_type) == principal_hash
                ):
                    conn.execute(
                        text(
                            "UPDATE contacts SET canonical_name = :erased_name, "
                            "primary_email = NULL, primary_phone = NULL, erased_at = :now "
                            "WHERE tenant_id = :tenant_id AND contact_id = CAST(:contact_id AS uuid)"
                        ),
                        {
                            "tenant_id": tenant_id,
                            "contact_id": contact_id,
                            "erased_name": f"[ERASED:{contact_id[:8]}]",
                            "now": current,
                        },
                    )

            # 4. Strip matching stakeholder PII from ckg_account_projections JSONB
            proj_rows = conn.execute(
                text("SELECT account_id, payload FROM ckg_account_projections WHERE tenant_id = :tenant_id"),
                {"tenant_id": tenant_id},
            ).fetchall()
            for p_row in proj_rows:
                account_id = str(p_row[0])
                raw_payload = p_row[1]
                payload = json.loads(raw_payload) if isinstance(raw_payload, str) else raw_payload
                if not isinstance(payload, dict):
                    continue
                stakeholders = payload.get("stakeholders")
                if not isinstance(stakeholders, list):
                    continue
                modified = False
                for stk in stakeholders:
                    if not isinstance(stk, dict):
                        continue
                    stk_val = (
                        stk.get("email")
                        if id_type == "email"
                        else (stk.get("phone") if id_type == "phone" else stk.get("id"))
                    )
                    if (
                        isinstance(stk_val, str)
                        and stk_val
                        and hash_identifier(stk_val, id_type) == principal_hash
                    ):
                        sid = str(stk.get("id") or account_id)
                        stk["name"] = f"[ERASED:{sid[:8]}]"
                        stk["email"] = ""
                        stk["phone"] = None
                        stk["suppressed"] = True
                        stk["suppressionReason"] = "dpdp_gdpr_erasure"
                        modified = True
                if modified:
                    conn.execute(
                        text(
                            "UPDATE ckg_account_projections SET payload = CAST(:payload AS jsonb), "
                            "updated_at = :now WHERE tenant_id = :tenant_id AND account_id = :account_id"
                        ),
                        {
                            "tenant_id": tenant_id,
                            "account_id": account_id,
                            "payload": json.dumps(payload),
                            "now": current,
                        },
                    )

        if not isinstance(suppression_store, PostgresSuppressionStore):
            suppression_store.add_tombstone(  # type: ignore[attr-defined]
                tenant_id=tenant_id,
                identifier=principal_identifier,
                identifier_type=id_type,
                reason="dpdp_gdpr_erasure",
            )
        return ErasureJob(
            erasure_job_id=str(row[0]),
            tenant_id=str(row[1]),
            principal_hash=principal_hash,
            identifier_type=id_type,
            status="completed",
            notice_sent_at=row[5],
            execute_after=row[6],
            completed_at=current,
        )

    def list_erasures(self, tenant_id: str) -> list[ErasureJob]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    "SELECT erasure_job_id, tenant_id, principal_hash, identifier_type, status, "
                    "notice_sent_at, execute_after, completed_at FROM erasure_jobs "
                    "WHERE tenant_id = :tenant_id ORDER BY notice_sent_at DESC"
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return [
            ErasureJob(
                erasure_job_id=str(r[0]),
                tenant_id=str(r[1]),
                principal_hash=str(r[2]),
                identifier_type=r[3],
                status=r[4],
                notice_sent_at=r[5],
                execute_after=r[6],
                completed_at=r[7],
            )
            for r in rows
        ]
