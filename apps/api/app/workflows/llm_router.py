"""India-only / air-gapped PydanticAI-compatible LLM router with tiering, caching, and spend caps."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, Field, model_validator

_ALLOWED_VPC_REGIONS: dict[str, set[str]] = {
    "bedrock": {"ap-south-1", "ap-south-2"},  # Mumbai / Hyderabad only
    "vertex": {"asia-south1"},  # Mumbai only
}
_LOCAL_PROVIDERS = {"vllm", "ollama"}


class ModelTier(StrEnum):
    EXTRACTION = "extraction"
    SYNTHESIS = "synthesis"


class SpendCapExceededError(RuntimeError):
    """Raised when a tenant LLM request would exceed its configured spend cap."""


class LlmResponse(BaseModel):
    text: str
    model: str
    provider: str
    region: str
    tier: ModelTier
    cached: bool = False
    cost_inr: float = 0.0


class LlmProvider(Protocol):
    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]: ...


class LlmRouterConfig(BaseModel):
    provider: Literal["bedrock", "vertex", "vllm", "ollama"] = "ollama"
    region: str = "local"
    airgapped_mode: bool = True
    fast_model: str = "qwen2.5:7b"
    reasoning_model: str = "qwen2.5:32b"
    tenant_spend_cap_inr: float = Field(default=500.0, ge=0.0)
    estimated_call_cost_inr: float = Field(default=6.0, ge=0.0)

    @model_validator(mode="after")
    def validate_residency_and_airgap(self) -> LlmRouterConfig:
        if self.airgapped_mode:
            if self.provider not in _LOCAL_PROVIDERS:
                raise ValueError(
                    f"Cloud provider {self.provider!r} is forbidden when airgapped_mode=True; "
                    f"use one of {sorted(_LOCAL_PROVIDERS)}"
                )
            return self

        if self.provider in _LOCAL_PROVIDERS:
            return self

        allowed = _ALLOWED_VPC_REGIONS.get(self.provider, set())
        if self.region not in allowed:
            raise ValueError(
                f"Region {self.region!r} is forbidden for provider {self.provider!r}; "
                f"India-only regions allowed: {sorted(allowed)}"
            )
        return self


class StubLlmProvider:
    """Deterministic air-gap-safe LLM provider for unit tests and offline previews."""

    def __init__(self, default_text: str = "", cost_per_call_inr: float = 1.0) -> None:
        self.default_text = default_text
        self.cost_per_call_inr = cost_per_call_inr
        self.call_count = 0

    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]:
        self.call_count += 1
        return self.default_text or f"[{model}:{tier.value}] {prompt[:80]}", self.cost_per_call_inr


class LlmRouter:
    """Routes extraction vs synthesis tiers with prompt caching and per-tenant spend caps."""

    def __init__(self, config: LlmRouterConfig, *, provider: LlmProvider | None = None) -> None:
        self.config = config
        self._provider: LlmProvider = provider or StubLlmProvider(
            cost_per_call_inr=config.estimated_call_cost_inr
        )
        self._cache: dict[tuple[str, ModelTier, str], LlmResponse] = {}
        self._spend_inr: dict[str, float] = {}

    def select_model(self, tier: ModelTier) -> str:
        return self.config.fast_model if tier == ModelTier.EXTRACTION else self.config.reasoning_model

    def tenant_spend_inr(self, tenant_id: str) -> float:
        return round(self._spend_inr.get(tenant_id, 0.0), 4)

    async def generate(
        self,
        *,
        tenant_id: str,
        tier: ModelTier,
        prompt: str,
        cache_key: str | None = None,
    ) -> LlmResponse:
        effective_key = cache_key or prompt
        cache_tuple = (tenant_id, tier, effective_key)
        if cache_tuple in self._cache:
            return self._cache[cache_tuple].model_copy(update={"cached": True})

        current_spend = self._spend_inr.get(tenant_id, 0.0)
        if current_spend + self.config.estimated_call_cost_inr > self.config.tenant_spend_cap_inr:
            raise SpendCapExceededError(
                f"Tenant {tenant_id!r} would exceed spend cap INR {self.config.tenant_spend_cap_inr}"
            )

        model = self.select_model(tier)
        text, cost_inr = await self._provider.complete(model=model, prompt=prompt, tier=tier)
        self._spend_inr[tenant_id] = current_spend + cost_inr

        response = LlmResponse(
            text=text,
            model=model,
            provider=self.config.provider,
            region=self.config.region,
            tier=tier,
            cached=False,
            cost_inr=cost_inr,
        )
        self._cache[cache_tuple] = response
        return response
