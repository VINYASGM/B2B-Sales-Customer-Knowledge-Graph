"""TDD tests for Signal-to-Meeting analytics & burn-budget endpoint."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.graph.contracts import AuthContext
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.workflows.signal_analytics import compute_signal_analytics


def _auth(*, allow_unrestricted: bool = True) -> AuthContext:
    return AuthContext(
        subject_id="mgr-1",
        tenant_id="tenant-demo",
        roles=["manager"],
        scopes=["ckg:read"],
        allow_unrestricted_territories=allow_unrestricted,
    )


def test_compute_signal_analytics_empty_and_populated() -> None:
    empty = compute_signal_analytics([], approved_count=0)
    assert empty.total_signals == 0
    assert empty.actionability_rate == 0.0
    assert empty.meets_actionability_target is False
    assert empty.signal_to_meeting_rate == 0.0

    repo = InMemoryGraphRepository(seed=True)
    signals = repo.list_signals(_auth())
    metrics = compute_signal_analytics(signals, approved_count=1)
    assert metrics.total_signals == len(signals)
    assert metrics.actionable_count == sum(1 for s in signals if s.actionable)
    assert metrics.suppressed_by_fire_count == sum(1 for s in signals if s.suppressed_by_fire)
    assert metrics.suppressed_by_dpdp_count == sum(1 for s in signals if s.suppressed_by_dpdp)
    assert metrics.approved_outreach_count == 1
    assert metrics.target_actionability_rate == 0.30
    assert metrics.meets_actionability_target == (metrics.actionability_rate >= 0.30)
    assert sum(metrics.by_severity_tier.values()) == metrics.total_signals
    assert sum(metrics.by_bucket.values()) == metrics.total_signals


def test_signals_analytics_endpoint_requires_auth_and_returns_camel_json() -> None:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-signal-analytics-only",
    )
    app = create_app(
        repo=InMemoryGraphRepository(seed=True),
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    stub = LocalOIDCDevStub(settings=settings)
    client = TestClient(app)

    assert client.get("/api/signals/analytics").status_code == 401

    token = stub.issue_token(
        user_id="mgr-1",
        tenant_id="tenant-demo",
        roles=["manager"],
        scopes=["ckg:read"],
    )
    resp = client.get(
        "/api/signals/analytics",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "totalSignals" in data
    assert "actionabilityRate" in data
    assert "meetsActionabilityTarget" in data
    assert "bySeverityTier" in data
    assert "byBucket" in data
    assert data["targetActionabilityRate"] == 0.3
