"""India-only / air-gapped LLM router with live Ollama/vLLM/VPC adapters, caching, and spend ledger."""

from __future__ import annotations

import asyncio
import ipaddress
from collections.abc import Callable
from enum import StrEnum
from typing import Any, Literal, Protocol
from urllib.parse import urlparse
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field, model_validator

_ALLOWED_VPC_REGIONS: dict[str, set[str]] = {
    "bedrock": {"ap-south-1", "ap-south-2"},  # Mumbai / Hyderabad only
    "vertex": {"asia-south1"},  # Mumbai only
}
_LOCAL_PROVIDERS = {"vllm", "ollama"}
_LOCAL_SERVICE_NAMES = frozenset({"localhost", "127.0.0.1", "::1", "ollama", "vllm", "host.docker.internal"})
_RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})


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


class SpendLedger(Protocol):
    def get_total_spend_inr(self, tenant_id: str) -> float: ...

    def record_spend(
        self,
        *,
        tenant_id: str,
        provider: str,
        model: str,
        region: str,
        tier: ModelTier,
        cost_inr: float,
    ) -> None: ...


class InMemorySpendLedger:
    """In-memory tenant spend ledger suitable for unit tests and dev mode."""

    def __init__(self) -> None:
        self._totals: dict[str, float] = {}

    def get_total_spend_inr(self, tenant_id: str) -> float:
        return self._totals.get(tenant_id, 0.0)

    def record_spend(
        self,
        *,
        tenant_id: str,
        provider: str,
        model: str,
        region: str,
        tier: ModelTier,
        cost_inr: float,
    ) -> None:
        del provider, model, region, tier
        self._totals[tenant_id] = self._totals.get(tenant_id, 0.0) + cost_inr


class PostgresSpendLedger:
    """PostgreSQL 17 RLS-scoped spend ledger backed by llm_spend_ledger (migration 0006)."""

    def __init__(self, *, engine: Any | None = None, database_url: str | None = None) -> None:
        if engine is not None:
            self._engine = engine
        else:
            from sqlalchemy import create_engine

            from app.core.config import get_settings

            self._engine = create_engine(database_url or get_settings().database_url, pool_pre_ping=True)

    @staticmethod
    def _bind_tenant(conn: Any, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def get_total_spend_inr(self, tenant_id: str) -> float:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text("SELECT COALESCE(SUM(cost_inr), 0) FROM llm_spend_ledger WHERE tenant_id = :tenant_id"),
                {"tenant_id": tenant_id},
            ).fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0

    def record_spend(
        self,
        *,
        tenant_id: str,
        provider: str,
        model: str,
        region: str,
        tier: ModelTier,
        cost_inr: float,
    ) -> None:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO llm_spend_ledger (entry_id, tenant_id, provider, model, region, tier, cost_inr)
                    VALUES (CAST(:entry_id AS uuid), :tenant_id, :provider, :model, :region, :tier, :cost_inr)
                    """
                ),
                {
                    "entry_id": str(uuid4()),
                    "tenant_id": tenant_id,
                    "provider": provider,
                    "model": model,
                    "region": region,
                    "tier": tier.value,
                    "cost_inr": cost_inr,
                },
            )


def _validate_local_endpoint(base_url: str, *, airgapped_mode: bool) -> str:
    cleaned = base_url.rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Invalid LLM base_url: {base_url!r}")
    if airgapped_mode:
        host = parsed.hostname.lower()
        if host not in _LOCAL_SERVICE_NAMES:
            try:
                ip = ipaddress.ip_address(host)
                if not (ip.is_loopback or ip.is_private):
                    raise ValueError(f"Blocked non-local LLM host in air-gapped mode: {host}")
            except ValueError as exc:
                raise ValueError(f"Blocked external LLM host in air-gapped mode: {host}") from exc
    return cleaned


async def _post_json_with_retry(
    *,
    base_url: str,
    path: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None,
    timeout_seconds: float,
    max_retries: int,
    transport: httpx.AsyncBaseTransport | None,
) -> dict[str, Any]:
    last_error: Exception | None = None
    async with httpx.AsyncClient(
        base_url=base_url,
        timeout=timeout_seconds,
        transport=transport,
    ) as client:
        for attempt in range(max_retries + 1):
            try:
                resp = await client.post(path, json=payload, headers=headers)
                if resp.status_code in _RETRYABLE_STATUS_CODES and attempt < max_retries:
                    await asyncio.sleep(0.01 * (attempt + 1))
                    continue
                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, dict):
                    raise TypeError("LLM endpoint returned non-object JSON payload.")
                return data
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
                if attempt < max_retries:
                    await asyncio.sleep(0.01 * (attempt + 1))
                    continue
                raise
    raise last_error or RuntimeError("LLM request failed after retries.")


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


class OllamaLlmProvider:
    """Live HTTP client for local Ollama (/api/generate) with retry and air-gap enforcement."""

    def __init__(
        self,
        *,
        base_url: str = "http://localhost:11434",
        airgapped_mode: bool = True,
        cost_per_call_inr: float = 0.0,
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = _validate_local_endpoint(base_url, airgapped_mode=airgapped_mode)
        self.cost_per_call_inr = cost_per_call_inr
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._transport = transport

    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]:
        del tier
        data = await _post_json_with_retry(
            base_url=self.base_url,
            path="/api/generate",
            payload={"model": model, "prompt": prompt, "stream": False},
            headers=None,
            timeout_seconds=self.timeout_seconds,
            max_retries=self.max_retries,
            transport=self._transport,
        )
        return str(data.get("response", "")), self.cost_per_call_inr


class VllmLlmProvider:
    """Live OpenAI-compatible HTTP client for local vLLM (/v1/chat/completions)."""

    def __init__(
        self,
        *,
        base_url: str = "http://vllm:8000",
        airgapped_mode: bool = True,
        api_key: str | None = None,
        cost_per_call_inr: float = 0.0,
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = _validate_local_endpoint(base_url, airgapped_mode=airgapped_mode)
        self.api_key = api_key
        self.cost_per_call_inr = cost_per_call_inr
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._transport = transport

    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]:
        del tier
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else None
        data = await _post_json_with_retry(
            base_url=self.base_url,
            path="/v1/chat/completions",
            payload={"model": model, "messages": [{"role": "user", "content": prompt}]},
            headers=headers,
            timeout_seconds=self.timeout_seconds,
            max_retries=self.max_retries,
            transport=self._transport,
        )
        choices = data.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            raise ValueError("vLLM returned empty choices array.")
        message = choices[0].get("message") or {}
        return str(message.get("content", "")), self.cost_per_call_inr


class IndiaVpcLlmProvider:
    """India-VPC HTTP adapter for AWS Bedrock (ap-south-1/2) or GCP Vertex (asia-south1)."""

    def __init__(
        self,
        *,
        provider: Literal["bedrock", "vertex"],
        region: str,
        endpoint_url: str,
        airgapped_mode: bool = False,
        bearer_token: str | None = None,
        cost_per_call_inr: float = 6.0,
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if airgapped_mode:
            raise ValueError(f"Cloud provider {provider!r} is forbidden when airgapped_mode=True.")
        allowed = _ALLOWED_VPC_REGIONS.get(provider, set())
        if region not in allowed:
            raise ValueError(
                f"Region {region!r} violates India-only residency for {provider!r}; allowed: {sorted(allowed)}"
            )
        parsed = urlparse(endpoint_url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"VPC endpoint must use HTTPS: {endpoint_url!r}")
        self.provider = provider
        self.region = region
        self.endpoint_url = endpoint_url.rstrip("/")
        self.bearer_token = bearer_token
        self.cost_per_call_inr = cost_per_call_inr
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._transport = transport

    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]:
        del tier
        headers = {"Authorization": f"Bearer {self.bearer_token}"} if self.bearer_token else None
        data = await _post_json_with_retry(
            base_url=self.endpoint_url,
            path="/v1/completions",
            payload={"model": model, "prompt": prompt},
            headers=headers,
            timeout_seconds=self.timeout_seconds,
            max_retries=self.max_retries,
            transport=self._transport,
        )
        text = data.get("text") or data.get("output") or ""
        return str(text), self.cost_per_call_inr


SpendCallback = Callable[[str, str, str, float], None]


class LlmRouter:
    """Routes extraction vs synthesis tiers with prompt caching and per-tenant spend caps."""

    def __init__(
        self,
        config: LlmRouterConfig,
        *,
        provider: LlmProvider | None = None,
        spend_ledger: SpendLedger | None = None,
        on_spend: SpendCallback | None = None,
    ) -> None:
        self.config = config
        self._provider: LlmProvider = provider or StubLlmProvider(
            cost_per_call_inr=config.estimated_call_cost_inr
        )
        self._spend_ledger: SpendLedger = spend_ledger or InMemorySpendLedger()
        self._on_spend = on_spend
        self._cache: dict[tuple[str, ModelTier, str], LlmResponse] = {}

    def select_model(self, tier: ModelTier) -> str:
        return self.config.fast_model if tier == ModelTier.EXTRACTION else self.config.reasoning_model

    def tenant_spend_inr(self, tenant_id: str) -> float:
        return round(self._spend_ledger.get_total_spend_inr(tenant_id), 4)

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

        current_spend = self._spend_ledger.get_total_spend_inr(tenant_id)
        if current_spend + self.config.estimated_call_cost_inr > self.config.tenant_spend_cap_inr:
            raise SpendCapExceededError(
                f"Tenant {tenant_id!r} would exceed spend cap INR {self.config.tenant_spend_cap_inr}"
            )

        model = self.select_model(tier)
        text, cost_inr = await self._provider.complete(model=model, prompt=prompt, tier=tier)
        self._spend_ledger.record_spend(
            tenant_id=tenant_id,
            provider=self.config.provider,
            model=model,
            region=self.config.region,
            tier=tier,
            cost_inr=cost_inr,
        )
        if self._on_spend is not None:
            self._on_spend(tenant_id, self.config.provider, tier.value, cost_inr)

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


def build_llm_router_from_settings(
    settings: Any,
    *,
    spend_ledger: SpendLedger | None = None,
    on_spend: SpendCallback | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> LlmRouter:
    """Build an LlmRouter from Settings; never selects StubLlmProvider outside development."""
    provider_map: dict[str, Literal["bedrock", "vertex", "vllm", "ollama"]] = {
        "local_vllm": "vllm",
        "local_ollama": "ollama",
        "bedrock": "bedrock",
        "vertex": "vertex",
    }
    mapped = provider_map[settings.llm_provider]
    cfg = LlmRouterConfig(
        provider=mapped,
        region=settings.llm_region,
        airgapped_mode=settings.airgapped_mode,
        tenant_spend_cap_inr=getattr(settings, "llm_tenant_spend_cap_inr", 500.0),
    )
    base_url = getattr(settings, "llm_base_url", "") or ""
    provider: LlmProvider
    if mapped == "ollama":
        provider = OllamaLlmProvider(
            base_url=base_url or "http://localhost:11434",
            airgapped_mode=settings.airgapped_mode,
            transport=transport,
        )
    elif mapped == "vllm":
        provider = VllmLlmProvider(
            base_url=base_url or "http://vllm:8000",
            airgapped_mode=settings.airgapped_mode,
            transport=transport,
        )
    else:
        default_endpoint = (
            f"https://bedrock-runtime.{settings.llm_region}.amazonaws.com"
            if mapped == "bedrock"
            else f"https://{settings.llm_region}-aiplatform.googleapis.com"
        )
        provider = IndiaVpcLlmProvider(
            provider=mapped,
            region=settings.llm_region,
            endpoint_url=base_url or default_endpoint,
            airgapped_mode=settings.airgapped_mode,
            transport=transport,
        )
    return LlmRouter(cfg, provider=provider, spend_ledger=spend_ledger, on_spend=on_spend)
