"""Phase G1 TDD tests: live LlmRouter, PostgresSpendLedger, and spend metrics wiring."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.core.config import get_settings
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.mcp import InMemoryAuditLogger, LocalDevTokenVerifier
from app.workflows.llm_router import (
    LlmRouter,
    LlmRouterConfig,
    ModelTier,
    PostgresSpendLedger,
    SpendCapExceededError,
    StubLlmProvider,
)


@pytest.mark.asyncio
async def test_llm_router_invokes_on_spend_only_after_ledger_write() -> None:
    recorded: list[tuple[str, str, str, float]] = []

    def _on_spend(tenant_id: str, provider: str, tier: str, cost_inr: float) -> None:
        recorded.append((tenant_id, provider, tier, cost_inr))

    router = LlmRouter(
        LlmRouterConfig(
            provider="ollama",
            airgapped_mode=True,
            tenant_spend_cap_inr=5.0,
            estimated_call_cost_inr=3.0,
        ),
        provider=StubLlmProvider(default_text="ok", cost_per_call_inr=3.0),
        on_spend=_on_spend,
    )

    resp1 = await router.generate(
        tenant_id="tenant-a",
        tier=ModelTier.SYNTHESIS,
        prompt="hello",
        cache_key="k1",
    )
    assert resp1.cached is False
    assert recorded == [("tenant-a", "ollama", "synthesis", 3.0)]

    # Cache hit must not double-record spend metric
    resp2 = await router.generate(
        tenant_id="tenant-a",
        tier=ModelTier.SYNTHESIS,
        prompt="hello",
        cache_key="k1",
    )
    assert resp2.cached is True
    assert len(recorded) == 1

    # Spend cap rejection must not record spend metric
    with pytest.raises(SpendCapExceededError):
        await router.generate(
            tenant_id="tenant-a",
            tier=ModelTier.SYNTHESIS,
            prompt="second",
            cache_key="k2",
        )
    assert len(recorded) == 1


@pytest.mark.asyncio
async def test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AIRGAPPED_MODE", "true")
    monkeypatch.setenv("LLM_PROVIDER", "local_ollama")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434")
    get_settings.cache_clear()

    try:
        fake_repo = InMemoryGraphRepository()
        fake_engine = MagicMock()
        fake_repo._sync_engine = fake_engine  # type: ignore[attr-defined]

        app = create_app(
            repo=fake_repo,
            storage_backend="postgres",
            audit_logger=InMemoryAuditLogger(),
            token_verifier=LocalDevTokenVerifier(),
        )

        assert isinstance(app.state.spend_ledger, PostgresSpendLedger)
        assert isinstance(app.state.llm_router, LlmRouter)
        assert app.state.brief_workflow._llm_router is app.state.llm_router
        assert app.state.territory_workflow._llm_router is app.state.llm_router

        # Simulate successful spend callback -> verify Prometheus counter increments
        assert app.state.llm_router._on_spend is not None
        app.state.llm_router._on_spend("tenant-a", "ollama", "synthesis", 2.5)
        prom = app.state.metrics.render_prometheus()
        assert 'ckg_llm_spend_inr_total{tenant_id="tenant-a",provider="ollama",tier="synthesis"} 2.5000' in prom
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AIRGAPPED_MODE", "true")
    get_settings.cache_clear()

    try:
        app_default = create_app(storage_backend="memory")
        assert app_default.state.llm_router is None
        assert app_default.state.brief_workflow._llm_router is None
        assert app_default.state.territory_workflow._llm_router is None

        injected = LlmRouter(
            LlmRouterConfig(provider="ollama", airgapped_mode=True, estimated_call_cost_inr=1.5),
            provider=StubLlmProvider(default_text="injected", cost_per_call_inr=1.5),
        )
        app_injected = create_app(storage_backend="memory", llm_router=injected)
        assert app_injected.state.llm_router is injected
        assert app_injected.state.brief_workflow._llm_router is injected
        assert app_injected.state.territory_workflow._llm_router is injected

        await injected.generate(
            tenant_id="tenant-mem",
            tier=ModelTier.EXTRACTION,
            prompt="test",
            cache_key="m1",
        )
        prom = app_injected.state.metrics.render_prometheus()
        assert 'ckg_llm_spend_inr_total{tenant_id="tenant-mem",provider="ollama",tier="extraction"} 1.5000' in prom
    finally:
        get_settings.cache_clear()
