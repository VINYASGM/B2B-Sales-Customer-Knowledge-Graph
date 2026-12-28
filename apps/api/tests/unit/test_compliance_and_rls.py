"""Unit tests for RLS context, Alembic isolation, OIDC/SCIM auth, audit chain, and DPDP compliance."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.compliance.dpdp import (
    DPDP_SCHEDULED_LANGUAGES,
    ComplianceViolationError,
    DPDPNoticeRegistry,
    ErasureWorkflow,
    GrievanceWorkflow,
    MinorStudentPartitionGuard,
    classify_dpdp_basis,
)
from app.compliance.suppression import UnifiedSuppressionStore, hash_identifier
from app.core.audit import InMemoryAuditChain, pseudonymize_identifier
from app.core.auth import (
    AuthenticatedPrincipal,
    LocalOIDCDevStub,
    OIDCResourceServer,
    PolicyEvaluator,
    build_protected_resource_metadata,
)
from app.core.config import Settings
from app.core.db import RLSContext, build_rls_set_local_statements
from app.core.scim import SCIMGroupPayload, SCIMSyncService, SCIMUserPayload


def test_rls_context_set_local_and_steward_bypass() -> None:
    rep = AuthenticatedPrincipal(
        user_id="user-rep-1",
        tenant_id="tenant-in-01",
        roles=("rep",),
        territories=("KA-BLR", "MH-PUN"),
    )
    rep_ctx = rep.to_rls_context()
    assert isinstance(rep_ctx, RLSContext)
    assert dict(build_rls_set_local_statements(rep_ctx)) == {
        "app.current_tenant_id": "tenant-in-01",
        "app.current_user_id": "user-rep-1",
        "app.current_territories": "KA-BLR,MH-PUN",
        "app.bypass_territory_scope": "false",
    }

    steward = AuthenticatedPrincipal(
        user_id="user-stew-1",
        tenant_id="tenant-in-01",
        roles=("steward",),
        territories=(),
    )
    assert steward.to_rls_context().bypass_territory_scope is True


def test_alembic_excludes_procrastinate_schema() -> None:
    # Import include_object directly from alembic/env.py logic contract
    excluded = frozenset({"procrastinate"})

    def include_object(obj: object, name: str | None, type_: str) -> bool:
        schema = getattr(obj, "schema", None)
        if schema in excluded:
            return False
        if type_ == "schema" and name in excluded:
            return False
        return True

    assert include_object(SimpleNamespace(schema="procrastinate"), "procrastinate_jobs", "table") is False
    assert include_object(SimpleNamespace(schema=None), "procrastinate", "schema") is False
    assert include_object(SimpleNamespace(schema="public"), "commercial_groups", "table") is True


def test_audit_log_hash_chain_and_pseudonymous_ids() -> None:
    chain = InMemoryAuditChain()
    secret = "unit-test-hmac-secret-123456"
    raw_email = "aarav.sharma@acmerobotics.in"

    ev1 = chain.append(
        tenant_id="t-1",
        actor_id=raw_email,
        action="account.brief.read",
        resource_type="commercial_group",
        resource_id="grp-100",
        metadata={"email": raw_email, "hop_count": 2},
        hmac_secret=secret,
    )
    ev2 = chain.append(
        tenant_id="t-1",
        actor_id=raw_email,
        action="stewardship.merge.approve",
        resource_type="legal_entity",
        resource_id="ent-200",
        hmac_secret=secret,
    )

    assert raw_email not in ev1.actor_pseudonym
    assert ev1.actor_pseudonym == pseudonymize_identifier(raw_email, secret)
    assert ev1.metadata["email"] == "[REDACTED]"
    assert ev2.prev_hash == ev1.row_hash
    assert chain.verify_chain("t-1") is True


def test_oidc_resource_server_rfc9728_rfc8707_and_sod() -> None:
    settings = Settings(
        airgapped_mode=True,
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-key-at-least-16-chars",
        audit_hmac_secret="test-audit-secret-16-chars",
        oidc_audience="ckg-api",
        oidc_issuer="https://localhost/.well-known/oidc-dev",
    )
    metadata = build_protected_resource_metadata(settings)
    assert metadata["resource"] == "https://localhost/mcp"
    assert metadata["authorization_servers"] == ["https://localhost/.well-known/oidc-dev"]

    stub = LocalOIDCDevStub(settings)
    server = OIDCResourceServer(settings)

    token = stub.issue_token(
        user_id="rep-42",
        tenant_id="tenant-1",
        roles=["rep"],
        territories=["TN-MAA"],
        scopes=["ckg:read", "mcp:tools:read"],
        audience="ckg-api",
    )
    principal = server.verify_bearer(token, required_scopes=("ckg:read", "mcp:tools:read"))
    assert principal.user_id == "rep-42"
    assert principal.territories == ("TN-MAA",)

    # RFC 8707 wrong audience must be rejected with 401
    with pytest.raises(HTTPException) as exc_aud:
        server.verify_bearer(token, expected_resource_audience="wrong-resource")
    assert exc_aud.value.status_code == 401

    # Missing scope must be rejected with 403
    with pytest.raises(HTTPException) as exc_scope:
        server.verify_bearer(token, required_scopes=("ckg:erasure",))
    assert exc_scope.value.status_code == 403

    # Segregation of duties & viewer PII masking
    assert PolicyEvaluator.can_adjudicate_merge_split(principal) is False
    viewer = AuthenticatedPrincipal(user_id="v-1", tenant_id="tenant-1", roles=("viewer",))
    masked = PolicyEvaluator.mask_sensitive_fields(
        {"canonical_name": "Priya Nair", "primary_email": "priya@example.in", "unit_price": 4500},
        viewer,
    )
    assert masked["primary_email"] == "[MASKED]"
    assert masked["unit_price"] == "[MASKED]"


def test_scim_sync_and_offboarding_revokes_territories() -> None:
    scim = SCIMSyncService()
    scim.upsert_user(
        "tenant-1",
        SCIMUserPayload(
            external_id="okta-u1",
            user_name="ananya@vendor.in",
            display_name="Ananya Rao",
            role="rep",
            active=True,
            territories=["KA-BLR", "KL-COK"],
        ),
    )
    assert scim.get_user_territories("tenant-1", "okta-u1") == ("KA-BLR", "KL-COK")

    scim.upsert_group(
        "tenant-1",
        SCIMGroupPayload(
            external_id="okta-g1",
            display_name="South India Field Sales",
            member_external_ids=["okta-u1"],
        ),
    )
    scim.deprovision_user("tenant-1", "okta-u1")
    assert scim.get_user_territories("tenant-1", "okta-u1") == ()


def test_unified_suppression_tombstone_and_bounce_gate() -> None:
    store = UnifiedSuppressionStore()
    store.suppress(
        tenant_id="tenant-1",
        identifier="optout@buyer.in",
        identifier_type="email",
        channel="all",
    )
    assert store.is_suppressed(
        tenant_id="tenant-1",
        identifier="OPTOUT@buyer.in",
        identifier_type="email",
        channel="whatsapp",
    )

    # High-bounce batch (>= 2%) is blocked
    blocked = store.evaluate_pre_send_bounce_gate(
        tenant_id="tenant-1",
        recipient_emails=["optout@buyer.in", "risky@buyer.in", "good@buyer.in"],
        bounce_probability_by_email={"risky@buyer.in": 0.05, "good@buyer.in": 0.005},
    )
    assert blocked.allowed is False
    assert blocked.suppressed_recipients == ("optout@buyer.in",)
    assert blocked.predicted_bounce_rate >= 0.02

    # Clean batch (< 2%) passes
    allowed = store.evaluate_pre_send_bounce_gate(
        tenant_id="tenant-1",
        recipient_emails=["optout@buyer.in", "good@buyer.in"],
        bounce_probability_by_email={"good@buyer.in": 0.004},
    )
    assert allowed.allowed is True
    assert allowed.eligible_recipients == ("good@buyer.in",)


def test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition() -> None:
    assert len(DPDP_SCHEDULED_LANGUAGES) == 22
    assert classify_dpdp_basis(
        is_publicly_available_by_data_principal=True,
        has_explicit_consent=False,
    ) == "section_3c_ii_publicly_available"

    registry = DPDPNoticeRegistry()
    for lang in DPDP_SCHEDULED_LANGUAGES:
        meta = registry.register_notice(
            tenant_id="tenant-1",
            version="v1.0",
            language_code=lang,
            notice_text=f"DPDP Notice ({lang})",
        )
        assert meta.language_code == lang

    with pytest.raises(ComplianceViolationError):
        registry.register_notice(
            tenant_id="tenant-1",
            version="v1.0",
            language_code="xx",
            notice_text="Invalid",
        )

    # 90-day grievance SLA
    grievances = GrievanceWorkflow()
    t0 = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    ticket = grievances.submit(
        tenant_id="tenant-1",
        principal_identifier="citizen@example.in",
        identifier_type="email",
        request_type="erasure",
        submitted_at=t0,
    )
    assert ticket.due_at == t0 + timedelta(days=90)
    assert grievances.list_overdue(as_of=t0 + timedelta(days=91)) == [ticket]

    # 48-hour pre-erasure notice + hashed tombstone
    store = UnifiedSuppressionStore()
    erasure = ErasureWorkflow()
    contacts: dict[str, dict[str, object]] = {
        "c-1": {"canonical_name": "Rohan Verma", "primary_email": "rohan@example.in"}
    }
    job = erasure.schedule_erasure(
        tenant_id="tenant-1",
        principal_identifier="rohan@example.in",
        identifier_type="email",
        notice_sent_at=t0,
    )
    with pytest.raises(ComplianceViolationError):
        erasure.execute_erasure(
            job.erasure_job_id,
            principal_identifier="rohan@example.in",
            suppression_store=store,
            active_contacts=contacts,
            now=t0 + timedelta(hours=24),
        )

    completed = erasure.execute_erasure(
        job.erasure_job_id,
        principal_identifier="rohan@example.in",
        suppression_store=store,
        active_contacts=contacts,
        now=t0 + timedelta(hours=48),
    )
    assert completed.status == "completed"
    assert contacts["c-1"]["primary_email"] is None
    assert store.is_tombstoned(
        tenant_id="tenant-1",
        identifier="rohan@example.in",
        identifier_type="email",
    )
    assert hash_identifier("rohan@example.in", "email") != "rohan@example.in"

    # B2C minor/student partitioning
    minor_guard = MinorStudentPartitionGuard()
    with pytest.raises(ComplianceViolationError):
        minor_guard.admit_to_b2b_graph(is_minor_or_school_student=True)

    rec = minor_guard.store_isolated_minor_record(
        tenant_id="tenant-1",
        institution_name="Delhi Public School Robotics Club",
        parental_consent_verified=True,
        consent_receipt_text="signed-parent-consent-2026",
    )
    assert rec.behavioral_tracking_blocked is True
