"""HuggingFace TEI embedding client for Qwen/Qwen3-Embedding-0.6B (1024 dims)."""

from __future__ import annotations

import ipaddress
import math
from urllib.parse import urlparse

import httpx

EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_DIM = 1024
DEFAULT_QUERY_INSTRUCTION = (
    "Given a B2B sales query, retrieve relevant account evidence and bi-temporal assertions"
)
_LOCAL_SERVICE_NAMES = {"localhost", "127.0.0.1", "::1", "tei", "embeddings"}


class AirgapViolationError(ValueError):
    """Raised when an external host is configured while AIRGAPPED_MODE=true."""


class EmbeddingDimensionError(ValueError):
    """Raised when an embedding vector does not match the pinned 1024 dimensions."""


def _validate_host(base_url: str, airgapped_mode: bool) -> str:
    cleaned = base_url.rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Invalid TEI base_url: {base_url!r}")
    if airgapped_mode:
        host = parsed.hostname.lower()
        if host not in _LOCAL_SERVICE_NAMES:
            try:
                ip = ipaddress.ip_address(host)
                if not (ip.is_loopback or ip.is_private):
                    raise AirgapViolationError(f"Blocked non-local TEI host in air-gapped mode: {host}")
            except ValueError as exc:
                if isinstance(exc, AirgapViolationError):
                    raise
                raise AirgapViolationError(f"Blocked external TEI host in air-gapped mode: {host}") from exc
    return cleaned


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


class TeiEmbeddingClient:
    """Async client for HuggingFace Text Embeddings Inference (/v1/embeddings)."""

    def __init__(
        self,
        base_url: str = "http://tei:8080",
        *,
        model: str = EMBEDDING_MODEL,
        expected_dim: int = EMBEDDING_DIM,
        airgapped_mode: bool = True,
        max_batch_size: int = 32,
        timeout_seconds: float = 10.0,
        normalize: bool = True,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = _validate_host(base_url, airgapped_mode)
        self.model = model
        self.expected_dim = expected_dim
        self.airgapped_mode = airgapped_mode
        self.max_batch_size = max_batch_size
        self.timeout_seconds = timeout_seconds
        self.normalize = normalize
        self._transport = transport

    async def _post_embeddings(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        results: list[list[float]] = []
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self._transport,
        ) as client:
            for i in range(0, len(texts), self.max_batch_size):
                batch = texts[i : i + self.max_batch_size]
                resp = await client.post(
                    "/v1/embeddings",
                    json={"model": self.model, "input": batch},
                )
                resp.raise_for_status()
                items = sorted(resp.json()["data"], key=lambda item: item["index"])
                if len(items) != len(batch):
                    raise ValueError(f"Expected {len(batch)} embeddings, received {len(items)}")
                for item in items:
                    vec = [float(x) for x in item["embedding"]]
                    if len(vec) != self.expected_dim:
                        raise EmbeddingDimensionError(
                            f"Expected {self.expected_dim}-dim embedding, got {len(vec)}"
                        )
                    results.append(_l2_normalize(vec) if self.normalize else vec)
        return results

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed raw documents/assertions at index time without instruction prefix."""
        return await self._post_embeddings(texts)

    async def embed_query(
        self,
        query: str,
        instruction: str = DEFAULT_QUERY_INSTRUCTION,
    ) -> list[float]:
        """Embed a retrieval query with asymmetric English instruction prefix (ADR-0010)."""
        formatted = f"Instruct: {instruction}\nQuery: {query}"
        vectors = await self._post_embeddings([formatted])
        return vectors[0]
