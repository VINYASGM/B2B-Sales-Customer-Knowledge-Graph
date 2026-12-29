"""Phase C1 RED tests: live Ollama/vLLM/VPC LLM providers, air-gap checks, and persistent spend ledger."""
from __future__ import annotations

import json

import httpx
import pytest

from app.core.config import Settings
from app.workflows.llm_router import (
    LlmRouter,
    LlmRouterConfig,
    ModelTier,
    SpendCapExceededError,
)


@pytest.mark.asyncio
async def test_ollama_provider_posts_generate_and_retries_transient_503() -> None:
    from app.workflows.llm_router import OllamaLlmProvider

    calls = 0

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.path == "/api/generate"
        body = json.loads(request.content)
        assert body["model"] == "qwen2.5:7b"
        assert body["stream"] is False
        if calls == 1:
            return httpx.Response(503, json={"error": "busy"})
        return httpx.Response(200, json={"response": "Synthesized brief from Ollama"})

    provider = OllamaLlmProvider(
        base_url="http://localhost:11434",
        airgapped_mode=True,
        max_retries=2,
        transport=httpx.MockTransport(_handler),
    )
    text, cost = await provider.complete(model="qwen2.5:7b", prompt="Hello", tier=ModelTier.EXTRACTION)
    assert calls == 2
    assert text == "Synthesized brief from Ollama"
    assert cost >= 0.0


@pytest.mark.asyncio
async def test_vllm_provider_openai_compat_and_airgap_blocks_external_host() -> None:
    from app.workflows.llm_router import VllmLlmProvider

    with pytest.raises(ValueError, match="air-gapped"):
        VllmLlmProvider(base_url="https://api.openai.com", airgapped_mode=True)

    def _handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "vLLM output"}}]},
        )

    provider = VllmLlmProvider(
        base_url="http://vllm:8000",
        airgapped_mode=True,
        transport=httpx.MockTransport(_handler),
    )
    text, _ = await provider.complete(model="qwen2.5:32b", prompt="Summarize", tier=ModelTier.SYNTHESIS)
    assert text == "vLLM output"


@pytest.mark.asyncio
async def test_vpc_provider_enforces_india_regions() -> None:
    from app.workflows.llm_router import IndiaVpcLlmProvider

    with pytest.raises(ValueError, match="India-only"):
        IndiaVpcLlmProvider(
            provider="bedrock",
            region="us-east-1",
            endpoint_url="https://bedrock-runtime.us-east-1.amazonaws.com",
            airgapped_mode=False,
        )
    with pytest.raises(ValueError, match="airgapped_mode"):
        IndiaVpcLlmProvider(
            provider="vertex",
            region="asia-south1",
            endpoint_url="https://asia-south1-aiplatform.googleapis.com",
            airgapped_mode=True,
        )


@pytest.mark.asyncio
async def test_spend_ledger_persists_and_enforces_cap_across_router_instances() -> None:
    from app.workflows.llm_router import InMemorySpendLedger, OllamaLlmProvider

    def _handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"response": "ok"})

    ledger = InMemorySpendLedger()
    cfg = LlmRouterConfig(
        provider="ollama",
        region="local",
        airgapped_mode=True,
        tenant_spend_cap_inr=10.0,
        estimated_call_cost_inr=6.0,
    )
    p = OllamaLlmProvider(
        base_url="http://localhost:11434",
        cost_per_call_inr=6.0,
        transport=httpx.MockTransport(_handler),
    )

    r1 = LlmRouter(cfg, provider=p, spend_ledger=ledger)
    await r1.generate(tenant_id="t-cap", tier=ModelTier.EXTRACTION, prompt="call 1")

    # Fresh router instance shares persisted ledger and must block second call (6 + 6 > 10)
    r2 = LlmRouter(cfg, provider=p, spend_ledger=ledger)
    with pytest.raises(SpendCapExceededError):
        await r2.generate(tenant_id="t-cap", tier=ModelTier.EXTRACTION, prompt="call 2")


def test_build_llm_router_from_settings_never_uses_stub_in_production() -> None:
    from app.workflows.llm_router import StubLlmProvider, build_llm_router_from_settings

    prod_settings = Settings(
        environment="production",
        airgapped_mode=True,
        llm_provider="local_vllm",
        llm_region="local",
        oidc_jwks_url="http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs",
        oidc_dev_stub_enabled=False,
        audit_hmac_secret="prod-strong-audit-hmac-secret-32chars!",
    )
    router = build_llm_router_from_settings(prod_settings)
    assert not isinstance(router._provider, StubLlmProvider)
