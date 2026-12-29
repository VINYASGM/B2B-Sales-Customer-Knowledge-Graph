"""Phase 7A tests: single Alembic head, ckg_match_snapshots migration, and no runtime DDL by default."""
from __future__ import annotations

from pathlib import Path
from typing import Self
from unittest.mock import MagicMock

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.config import Settings
from app.graph import postgres_repo as pg_mod
from app.graph.postgres_repo import PostgresGraphRepository

API_DIR = Path(__file__).resolve().parents[2]


def _script_dir() -> ScriptDirectory:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    return ScriptDirectory.from_config(cfg)


def test_alembic_has_single_head_and_merges_both_branches() -> None:
    script = _script_dir()
    heads = script.get_heads()
    assert heads == ["0009_commerce_er_prospects_dpdp"]

    ancestors = {rev.revision for rev in script.walk_revisions("base", "heads")}
    assert "0002_audit_partition_helper" in ancestors
    assert "0003_runtime_territory_rls" in ancestors
    assert "0004_merge_heads" in ancestors
    assert "0005_match_snapshots" in ancestors
    assert "0006_compliance_and_scim_tables" in ancestors
    assert "0007_writebacks_and_phase6_rls" in ancestors
    assert "0008_evidence_reviews_docs" in ancestors
    assert "0009_commerce_er_prospects_dpdp" in ancestors


def test_snapshot_migration_defines_schema_rls_and_grants() -> None:
    mig_path = API_DIR / "alembic" / "versions" / "0005_match_snapshots.py"
    src = mig_path.read_text(encoding="utf-8")

    assert "CREATE TABLE ckg_match_snapshots" in src
    assert "match_id TEXT NOT NULL" in src
    assert "tenant_id TEXT NOT NULL" in src
    assert "payload JSONB NOT NULL" in src
    assert "created_at TIMESTAMPTZ NOT NULL DEFAULT now()" in src
    assert "PRIMARY KEY (tenant_id, match_id)" in src
    assert "ENABLE ROW LEVEL SECURITY" in src
    assert "FORCE ROW LEVEL SECURITY" in src
    assert "tenant_id = nullif(current_setting('app.current_tenant_id', true), '')" in src
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON" in src
    assert "TO ckg_app" in src


def test_postgres_repo_default_init_skips_privileged_ddl(monkeypatch: pytest.MonkeyPatch) -> None:
    executed_sql: list[str] = []

    class _FakeConn:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, stmt: object, *args: object, **kwargs: object) -> MagicMock:
            executed_sql.append(str(stmt))
            return MagicMock()

        def commit(self) -> None:
            pass

    class _FakeEngine:
        def connect(self) -> _FakeConn:
            return _FakeConn()

    monkeypatch.setattr(pg_mod, "create_engine", lambda *a, **kw: _FakeEngine())
    settings = Settings(database_url="postgresql+psycopg://ckg_app:pw@localhost:5432/ckg")

    PostgresGraphRepository(settings=settings)

    assert executed_sql == ["SELECT 1"]
    joined = "\n".join(executed_sql).upper()
    for forbidden in ("CREATE TABLE", "ALTER TABLE", "CREATE POLICY", "GRANT "):
        assert forbidden not in joined


def test_postgres_repo_explicit_ensure_schema_runs_ddl(monkeypatch: pytest.MonkeyPatch) -> None:
    called = {"count": 0}

    class _FakeConn:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, stmt: object, *args: object, **kwargs: object) -> MagicMock:
            return MagicMock()

        def commit(self) -> None:
            pass

    class _FakeEngine:
        def connect(self) -> _FakeConn:
            return _FakeConn()

    monkeypatch.setattr(pg_mod, "create_engine", lambda *a, **kw: _FakeEngine())
    monkeypatch.setattr(
        PostgresGraphRepository,
        "_ensure_runtime_tables",
        staticmethod(lambda conn: called.__setitem__("count", called["count"] + 1)),
    )
    settings = Settings(database_url="postgresql+psycopg://ckg_owner:pw@localhost:5432/ckg")

    PostgresGraphRepository(settings=settings, ensure_schema=True)
    assert called["count"] == 1


def _load_0005_module():
    import importlib.util

    mig_path = API_DIR / "alembic" / "versions" / "0005_match_snapshots.py"
    spec = importlib.util.spec_from_file_location("mig_0005_match_snapshots", mig_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_0005_upgrade_orders_validation_before_rls_and_marks_fresh_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mod = _load_0005_module()
    executed: list[str] = []
    monkeypatch.setattr(mod.op, "execute", lambda sql: executed.append(str(sql)))

    mod.upgrade()

    assert len(executed) >= 4
    ddl_block = executed[0]
    # Fresh table creation + ownership marker
    assert "CREATE TABLE ckg_match_snapshots" in ddl_block
    assert "COMMENT ON TABLE ckg_match_snapshots IS 'ckg:managed_by=0005_match_snapshots'" in ddl_block
    # Type, NOT NULL, default, and PK validations
    assert "('match_id', 'text')" in ddl_block
    assert "('tenant_id', 'text')" in ddl_block
    assert "('payload', 'jsonb')" in ddl_block
    assert "('created_at', 'timestamp with time zone')" in ddl_block
    assert "col_rec.is_nullable <> 'NO'" in ddl_block
    assert "lower(col_rec.column_default) NOT LIKE '%now()%'" in ddl_block
    assert "ARRAY['tenant_id', 'match_id']" in ddl_block
    assert "RAISE EXCEPTION" in ddl_block

    # RLS and grants happen strictly after the validation/creation block
    rls_idx = next(i for i, s in enumerate(executed) if "ENABLE ROW LEVEL SECURITY" in s)
    assert rls_idx > 0


def test_0005_downgrade_only_drops_migration_owned_table_and_preserves_adopted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mod = _load_0005_module()
    executed: list[str] = []
    monkeypatch.setattr(mod.op, "execute", lambda sql: executed.append(str(sql)))

    mod.downgrade()

    assert len(executed) == 1
    sql = executed[0]
    assert "obj_description(tbl_oid, 'pg_class')" in sql
    assert "IF marker IS NOT DISTINCT FROM 'ckg:managed_by=0005_match_snapshots' THEN" in sql
    assert "DROP POLICY IF EXISTS p_tenant_isolation_ckg_match_snapshots ON ckg_match_snapshots;" in sql
    assert "ALTER TABLE ckg_match_snapshots NO FORCE ROW LEVEL SECURITY;" in sql
    assert "ALTER TABLE ckg_match_snapshots DISABLE ROW LEVEL SECURITY;" in sql
    assert "DROP TABLE IF EXISTS ckg_match_snapshots;" in sql
