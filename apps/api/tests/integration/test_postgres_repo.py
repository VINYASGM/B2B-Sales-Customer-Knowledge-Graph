"""PostgreSQL 17 persistence, restart-survival, and Stage 2 RLS tenant-isolation tests.

Requires a disposable PostgreSQL 17 database URL in `TEST_POSTGRES_URL`.
"""
from __future__ import annotations

import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ContestedClusterInfo,
    DraftOutreach,
    FlaggedIssue,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    PossibleMatchCase,
    PossibleMatchSide,
)
from app.graph.postgres_repo import PostgresGraphRepository

TEST_PG_URL = os.getenv("TEST_POSTGRES_URL", "")


def _sample_account(account_id: str, tenant_id: str, territory: str = "MH-27") -> AccountRecord:
    return AccountRecord(
        id=account_id,
        name=f"Robotics {account_id}",
        industry="Industrial Automation",
        region="Pune",
        owner="Rep A",
        arr_inr_lakhs=25.0,
        tenant_id=tenant_id,
        territory=territory,
        hierarchy=HierarchyInfo(
            commercial_group="Group A",
            legal_entity=f"Robotics {account_id} Pvt Ltd",
            pan="AABCB4821K",
            gstin="27AABCB4821K1Z4",
            site_name="Chakan Plant",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        draft_outreach=DraftOutreach(
            subject="Hello",
            body="Body",
            target_stakeholder_id="stk-1",
        ),
    )


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_persistence_across_repo_restart() -> None:
    auth = AuthContext(
        subject_id="judge-1",
        tenant_id="tenant-pg-test",
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    repo1 = PostgresGraphRepository(database_url=TEST_PG_URL)
    flag = FlaggedIssue(
        id="flag-pg-persist-1",
        account_id="acc-pg-1",
        account_name="Test Robotics Pvt Ltd",
        claim_label="GSTIN",
        note="Verify persistence across restart",
        reported_by="judge@codered26.in",
        reported_at="2026-12-27",
        status="open",
    )
    repo1.create_flag(flag, auth)
    repo1.close()

    # Simulate FastAPI restart with fresh repository instance
    repo2 = PostgresGraphRepository(database_url=TEST_PG_URL)
    flags = repo2.list_flags(auth)
    assert any(f.id == "flag-pg-persist-1" for f in flags)
    resolved = repo2.resolve_flag("flag-pg-persist-1", auth)
    assert resolved is not None and resolved.status == "resolved"
    repo2.close()


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_runtime_tables_have_rls_enabled_and_forced() -> None:
    repo = PostgresGraphRepository(database_url=TEST_PG_URL)
    engine = create_engine(TEST_PG_URL)
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = current_schema()
                      AND c.relname IN (
                          'ckg_account_projections',
                          'ckg_stewardship_matches',
                          'ckg_stewardship_flags',
                          'ckg_signals',
                          'ckg_approved_drafts'
                      )
                    ORDER BY c.relname
                    """
                )
            ).fetchall()
        assert len(rows) == 5
        for relname, row_rls, force_rls in rows:
            assert row_rls is True, f"RLS not enabled on {relname}"
            assert force_rls is True, f"FORCE RLS not enabled on {relname}"
    finally:
        engine.dispose()
        repo.close()


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_rls_two_tenant_isolation_all_runtime_tables() -> None:
    suffix = uuid4().hex[:8]
    auth_a = AuthContext(
        subject_id="user-a",
        tenant_id=f"tenant-a-{suffix}",
        territories=["MH-27"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    auth_b = AuthContext(
        subject_id="user-b",
        tenant_id=f"tenant-b-{suffix}",
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )

    repo = PostgresGraphRepository(database_url=TEST_PG_URL)
    engine = create_engine(TEST_PG_URL)
    try:
        # A & B: Tenant A creates and reads its own account projection
        acc_id = f"acc-a-{suffix}"
        repo.upsert_account(_sample_account(acc_id, auth_a.tenant_id), auth_a)
        got_a = repo.get_account(acc_id, auth_a)
        assert got_a is not None and got_a.id == acc_id
        assert any(a.id == acc_id for a in repo.list_accounts(auth_a))

        # C: Tenant B cannot read Tenant A's account
        assert repo.get_account(acc_id, auth_b) is None
        assert all(a.id != acc_id for a in repo.list_accounts(auth_b))

        # D: Tenant B cannot modify or delete Tenant A's account even via direct SQL
        with engine.begin() as conn:
            conn.execute(
                text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": auth_b.tenant_id},
            )
            upd = conn.execute(
                text("UPDATE ckg_account_projections SET updated_at = now() WHERE account_id = :aid"),
                {"aid": acc_id},
            )
            dele = conn.execute(
                text("DELETE FROM ckg_account_projections WHERE account_id = :aid"),
                {"aid": acc_id},
            )
            assert upd.rowcount == 0
            assert dele.rowcount == 0

        # E & F: Tenant A creates a stewardship flag; Tenant B cannot read or resolve it
        flag_id = f"flag-a-{suffix}"
        repo.create_flag(
            FlaggedIssue(
                id=flag_id,
                account_id=acc_id,
                account_name="Robotics A",
                claim_label="GSTIN",
                note="Check state code",
                reported_by="user-a",
                reported_at="2026-12-27",
                status="open",
            ),
            auth_a,
        )
        assert any(f.id == flag_id for f in repo.list_flags(auth_a))
        assert all(f.id != flag_id for f in repo.list_flags(auth_b))
        assert repo.resolve_flag(flag_id, auth_b) is None
        resolved_a = repo.resolve_flag(flag_id, auth_a)
        assert resolved_a is not None and resolved_a.status == "resolved"

        # G: Missing/unset tenant context cannot expose tenant data
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.current_tenant_id', '', true)"))
            for table in (
                "ckg_account_projections",
                "ckg_stewardship_matches",
                "ckg_stewardship_flags",
                "ckg_signals",
                "ckg_approved_drafts",
            ):
                count = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
                assert count == 0, f"Unset tenant context exposed rows in {table}"

        # H: Matches, signals, and approved drafts isolation
        match_id = f"pm-a-{suffix}"
        repo.upsert_match(
            PossibleMatchCase(
                id=match_id,
                confidence=0.9,
                reason="Shared PAN",
                left=PossibleMatchSide(name="A", source="crm", pan="AABCB4821K", gstin="27AABCB4821K1Z4", city="Pune", email="a@a.in"),
                right=PossibleMatchSide(name="A2", source="tally", pan="AABCB4821K", gstin="27AABCB4821K1Z4", city="Pune", email="b@a.in"),
                survivorship_winner="left",
                status="pending",
            ),
            auth_a,
        )
        assert any(m.id == match_id for m in repo.list_matches(auth_a))
        assert all(m.id != match_id for m in repo.list_matches(auth_b))
        assert repo.adjudicate_match(match_id, "split", auth_b) is None
        assert repo.rollback_match(match_id, auth_b) is None
        assert repo.adjudicate_match(match_id, "split", auth_a) is not None
        assert repo.rollback_match(match_id, auth_a) is not None

        sig_id = f"sig-a-{suffix}"
        with engine.begin() as conn:
            conn.execute(
                text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": auth_a.tenant_id},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_signals (signal_id, tenant_id, payload)
                    VALUES (:sid, :tid, CAST(:payload AS jsonb))
                    """
                ),
                {
                    "sid": sig_id,
                    "tid": auth_a.tenant_id,
                    "payload": (
                        f'{{"id":"{sig_id}","accountId":"{acc_id}","accountName":"Robotics A",'
                        '"title":"Expansion","bucket":"Expansion","owner":"Rep A","detectedAt":"2026-12-27",'
                        '"actionable":true,"suppressedByFire":false,"suppressedByDpdp":false,'
                        '"epistemic":"OBSERVED_FACT","recommendedAction":"Call","draftSubject":"Hi",'
                        '"draftBody":"Body","provenanceSummary":"Tally"}'
                    ),
                },
            )
        assert any(s.id == sig_id for s in repo.list_signals(auth_a))
        assert all(s.id != sig_id for s in repo.list_signals(auth_b))

        draft_id = f"draft-a-{suffix}"
        assert repo.approve_draft(draft_id, auth_a) is True
        with engine.begin() as conn:
            conn.execute(
                text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": auth_b.tenant_id},
            )
            visible_b = conn.execute(
                text("SELECT count(*) FROM ckg_approved_drafts WHERE draft_id = :did"),
                {"did": draft_id},
            ).scalar_one()
            assert visible_b == 0

            # Cross-tenant insert under tenant-b context must fail RLS WITH CHECK
            with pytest.raises(SQLAlchemyError):
                conn.execute(
                    text("INSERT INTO ckg_approved_drafts (draft_id, tenant_id) VALUES (:did, :tid)"),
                    {"did": f"evil-{suffix}", "tid": auth_a.tenant_id},
                )
    finally:
        engine.dispose()
        repo.close()


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_territory_restrictions_preserved() -> None:
    """Verify I: core table territory RLS continues to work alongside Stage 2 runtime isolation."""
    suffix = uuid4().hex[:8]
    tenant_id = f"tenant-terr-{suffix}"
    engine = create_engine(TEST_PG_URL)
    try:
        with engine.begin() as conn:
            has_sites = conn.execute(
                text("SELECT to_regclass('public.sites_or_labs') IS NOT NULL")
            ).scalar_one()
            if not has_sites:
                pytest.skip("Alembic core tables (sites_or_labs) not migrated in TEST_POSTGRES_URL")

            conn.execute(
                text(
                    """
                    SELECT
                        set_config('app.current_tenant_id', :tid, true),
                        set_config('app.bypass_territory_scope', 'true', true)
                    """
                ),
                {"tid": tenant_id},
            )
            gid = str(uuid4())
            conn.execute(
                text("INSERT INTO commercial_groups (group_id, tenant_id, canonical_name) VALUES (:gid, :tid, 'Grp')"),
                {"gid": gid, "tid": tenant_id},
            )
            conn.execute(
                text(
                    "INSERT INTO sites_or_labs (site_id, tenant_id, group_id, site_name, site_type, territory_id) "
                    "VALUES (:sid, :tid, :gid, 'BLR Lab', 'lab', 'KA-BLR'), "
                    "(:sid2, :tid, :gid, 'Pune Plant', 'plant', 'MH-27')"
                ),
                {"sid": str(uuid4()), "sid2": str(uuid4()), "tid": tenant_id, "gid": gid},
            )

        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    SELECT
                        set_config('app.current_tenant_id', :tid, true),
                        set_config('app.current_territories', 'KA-BLR', true),
                        set_config('app.bypass_territory_scope', 'false', true)
                    """
                ),
                {"tid": tenant_id},
            )
            names = [
                r[0]
                for r in conn.execute(text("SELECT site_name FROM sites_or_labs ORDER BY site_name")).fetchall()
            ]
            assert names == ["BLR Lab"]
    finally:
        engine.dispose()


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_runtime_account_and_stewardship_territory_isolation() -> None:
    suffix = uuid4().hex[:8]
    tenant_id = f"tenant-rt-terr-{suffix}"
    admin_auth = AuthContext(
        subject_id="admin-1",
        tenant_id=tenant_id,
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    blr_rep = AuthContext(
        subject_id="rep-blr",
        tenant_id=tenant_id,
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=False,
    )
    both_rep = AuthContext(
        subject_id="rep-both",
        tenant_id=tenant_id,
        territories=["KA-BLR", "MH-BOM"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=False,
    )

    repo = PostgresGraphRepository(database_url=TEST_PG_URL)
    try:
        acc_blr = _sample_account(f"acc-blr-{suffix}", tenant_id, territory="KA-BLR")
        acc_bom = _sample_account(f"acc-bom-{suffix}", tenant_id, territory="MH-BOM")
        acc_multi = _sample_account(f"acc-multi-{suffix}", tenant_id, territory="MH-BOM").model_copy(
            update={
                "graph_nodes": [
                    GraphNodeData(
                        id=f"node-blr-{suffix}",
                        label="BLR Site",
                        tier=HierarchyTier.SITE_OR_LAB,
                        hop=1,
                        relationship="site",
                        provenance_id="prov-1",
                        tenant_id=tenant_id,
                        territory="KA-BLR",
                    )
                ]
            }
        )
        repo.upsert_account(acc_blr, admin_auth)
        repo.upsert_account(acc_bom, admin_auth)
        repo.upsert_account(acc_multi, admin_auth)

        # Bengaluru-only user cannot read Mumbai-only account (list or direct get)
        assert {a.id for a in repo.list_accounts(blr_rep)} == {acc_blr.id, acc_multi.id}
        assert repo.get_account(acc_bom.id, blr_rep) is None
        assert repo.get_account(acc_blr.id, blr_rep) is not None
        assert repo.get_account(acc_multi.id, blr_rep) is not None

        # User authorized for both territories sees all 3
        assert {a.id for a in repo.list_accounts(both_rep)} == {acc_blr.id, acc_bom.id, acc_multi.id}

        # Unauthorized stewardship flag / match operations on Mumbai-only account fail safely
        bom_flag = FlaggedIssue(
            id=f"flag-bom-{suffix}",
            account_id=acc_bom.id,
            account_name=acc_bom.name,
            claim_label="GSTIN",
            note="Check BOM",
            reported_by="admin-1",
            reported_at="2026-12-27",
            status="open",
        )
        repo.create_flag(bom_flag, admin_auth)
        assert all(f.id != bom_flag.id for f in repo.list_flags(blr_rep))
        assert repo.resolve_flag(bom_flag.id, blr_rep) is None
        with pytest.raises(PermissionError):
            repo.create_flag(bom_flag, blr_rep)

        # Unassigned accounts (None, "", "   ") are denied to territory-restricted reps
        for suffix_u, terr_val in (("none", None), ("empty", ""), ("ws", "   ")):
            u_acc = _sample_account(f"acc-{suffix_u}-{suffix}", tenant_id, territory=terr_val)  # type: ignore[arg-type]
            repo.upsert_account(u_acc, admin_auth)
            assert repo.get_account(u_acc.id, blr_rep) is None
            assert all(a.id != u_acc.id for a in repo.list_accounts(blr_rep))
            assert repo.get_account(u_acc.id, admin_auth) is not None

        # Draft approval enforces territory via account_id and signal_id
        assert repo.approve_draft(acc_blr.id, blr_rep) is True
        with pytest.raises(PermissionError):
            repo.approve_draft(acc_bom.id, blr_rep)
        with pytest.raises(PermissionError):
            repo.approve_draft(f"unknown-{suffix}", blr_rep)
    finally:
        repo.close()
