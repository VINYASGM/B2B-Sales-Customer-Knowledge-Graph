"""Phase 12 tests: extensible schema contracts, custom entities, and Alembic migration 0009."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient

from app.compliance.suppression import normalize_identifier
from app.graph import contracts as c
from app.main import create_app

API_DIR = Path(__file__).resolve().parents[2]


def _load_0009():
    mig_path = API_DIR / "alembic" / "versions" / "0009_commerce_er_prospects_dpdp.py"
    assert mig_path.exists()
    spec = importlib.util.spec_from_file_location("mig_0009", mig_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_migration_0009_revision_rls_and_identifier_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = _load_0009()
    assert mod.revision == "0009_commerce_er_prospects_dpdp"
    assert len(mod.revision) <= 32
    assert mod.down_revision == "0008_evidence_reviews_docs"

    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0009_commerce_er_prospects_dpdp"]

    executed: list[str] = []
    monkeypatch.setattr(mod.op, "execute", lambda sql: executed.append(str(sql)))
    mod.upgrade()
    sql = "\n".join(executed)

    for table in ("ckg_entity_types", "ckg_custom_entities", "ckg_public_prospects", "ckg_source_health"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in sql
        assert f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;" in sql
        assert f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;" in sql
        assert f"p_tenant_isolation_{table}" in sql
    assert "CHECK (order_count = 0)" in sql
    assert "'ip_address'" in sql and "'device_id'" in sql
    assert "ADD COLUMN IF NOT EXISTS purpose" in sql
    assert "ADD COLUMN IF NOT EXISTS lawful_basis" in sql
    assert "ADD COLUMN IF NOT EXISTS retention_until" in sql

    executed.clear()
    mod.downgrade()
    down = "\n".join(executed)
    assert "DELETE FROM suppression_tombstones WHERE identifier_type IN ('ip_address', 'device_id')" in down
    assert "DROP TABLE IF EXISTS ckg_source_health" in down


def test_normalize_ip_and_device_identifier() -> None:
    assert normalize_identifier("  ::ffff:203.0.113.42  ", "ip_address") == "203.0.113.42"
    assert normalize_identifier("2001:0DB8:0000:0000:0000:0000:0000:0001", "ip_address") == "2001:db8::1"
    assert normalize_identifier("  DEV-ABC-123 ", "device_id") == "dev-abc-123"


def test_postal_address_and_product_validators() -> None:
    addr = c.PostalAddress(
        street="Plot 10, Bhosari MIDC",
        city="Pune",
        district="Pune",
        state="Maharashtra",
        state_code="27",
        pin_code="411026",
        address_kind="shipping",
    )
    assert addr.pin_code == "411026"
    with pytest.raises(ValueError):
        c.PostalAddress(
            street="X", city="Y", district="Z", state="MH", state_code="27", pin_code="00123"
        )
    prod = c.ProductItem(sku="SRV-1", name="Servo", category="Servo Drives", hsn_code="8501")
    assert prod.hsn_code == "8501"
    with pytest.raises(ValueError):
        c.ProductItem(sku="SRV-1", name="Servo", category="Servo Drives", hsn_code="85")


def test_custom_entity_type_registration_and_crud() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    r_types = client.post(
        "/api/graph/schema/types",
        json={
            "typeKey": "distributor_contract",
            "displayName": "Distributor Contract",
            "description": "Channel partner contract metadata",
            "fieldsSchema": {"region": "string", "annualTargetInr": "number", "active": "boolean"},
            "classification": "business",
        },
    )
    assert r_types.status_code == 201
    assert r_types.json()["typeKey"] == "distributor_contract"

    r_ent = client.post(
        "/api/graph/entities",
        json={
            "typeKey": "distributor_contract",
            "accountId": "bajaj-precision-robotics",
            "label": "West India FY27 Channel Agreement",
            "attributes": {"region": "MH-27", "annualTargetInr": 5000000, "active": True},
        },
    )
    assert r_ent.status_code == 201
    assert r_ent.json()["typeKey"] == "distributor_contract"

    r_list = client.get("/api/graph/entities", params={"type_key": "distributor_contract", "account_id": "bajaj-precision-robotics"})
    assert r_list.status_code == 200
    assert any(item["label"] == "West India FY27 Channel Agreement" for item in r_list.json())

    # Unknown entity type rejected fail-closed
    r_bad = client.post(
        "/api/graph/entities",
        json={"typeKey": "unregistered_kind", "label": "Invalid"},
    )
    assert r_bad.status_code == 422
