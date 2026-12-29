"""Unit tests for Phase 7C.4B semantic search contracts, repositories, and endpoint."""
from __future__ import annotations

import json
import time

import httpx
import jwt
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.graph.contracts import AuthContext, SemanticSearchHit
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.graph.tei import EmbeddingDimensionError, TeiEmbeddingClient
from app.main import create_app


def _auth_test_settings() -> Settings:
    return Settings(
        environment="development",
        airgapped_mode=True,
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="phase7c-semantic-search-test-secret",
        audit_hmac_secret="phase7c-semantic-search-audit-secret",
    )


def _make_dev_token(scopes: list[str], *, tenant_id: str = "tenant-demo", territories: list[str] | None = None) -> str:
    s = _auth_test_settings()
    return jwt.encode(
        {
            "sub": "tester-7c4b",
            "tenant_id": tenant_id,
            "territories": territories or ["MH-27"],
            "scope": " ".join(scopes),
            "iss": s.oidc_issuer,
            "aud": s.oidc_audience,
            "exp": int(time.time()) + 300,
        },
        s.oidc_dev_stub_secret,
        algorithm="HS256",
    )


def test_semantic_search_hit_camel_case_serialization() -> None:
    hit = SemanticSearchHit(
        assertion_id="a-1",
        subject_id="acc-1",
        predicate="ARR",
        object_or_value="Robotics Pvt Ltd — 42L",
        epistemic_tier="OBSERVED_FACT",
        confidence=0.95,
        territory_id="MH-27",
        valid_from="2026-01-01T00:00:00Z",
        valid_until="infinity",
        similarity=0.88,
    )
    dumped = hit.model_dump(by_alias=True)
    assert dumped["assertionId"] == "a-1"
    assert dumped["subjectId"] == "acc-1"
    assert dumped["objectOrValue"] == "Robotics Pvt Ltd — 42L"
    assert dumped["epistemicTier"] == "OBSERVED_FACT"
    assert dumped["territoryId"] == "MH-27"
    assert dumped["similarity"] == 0.88


def test_in_memory_semantic_search_deterministic_and_scoped() -> None:
    repo = InMemoryGraphRepository(seed=True)
    auth_mh = AuthContext(
        subject_id="u1",
        tenant_id="tenant-demo",
        territories=["MH-27"],
        scopes=["ckg:read"],
    )
    hits = repo.semantic_search("Bajaj", auth_mh, limit=5)
    assert len(hits) >= 1
    assert all(h.similarity > 0 for h in hits)
    assert hits == sorted(hits, key=lambda h: (-h.similarity, -h.confidence, h.assertion_id))

    other_tenant = AuthContext(
        subject_id="u2",
        tenant_id="tenant-other",
        territories=["MH-27"],
        scopes=["ckg:read"],
    )
    assert repo.semantic_search("Bajaj", other_tenant, limit=5) == []

    with pytest.raises(ValueError, match="non-empty"):
        repo.semantic_search("   ", auth_mh)


@pytest.mark.asyncio
async def test_tei_client_validates_1024_dim_and_rejects_bad_dim() -> None:
    ok_vec = [0.1] * 1024
    transport_ok = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": ok_vec}]},
        )
    )
    client_ok = TeiEmbeddingClient(base_url="http://tei:8080", airgapped_mode=True, transport=transport_ok)
    q_vec = await client_ok.embed_query("robotics deal")
    assert len(q_vec) == 1024

    bad_vec = [0.1] * 512
    transport_bad = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            json={"data": [{"index": 0, "embedding": bad_vec}]},
        )
    )
    client_bad = TeiEmbeddingClient(base_url="http://tei:8080", airgapped_mode=True, transport=transport_bad)
    with pytest.raises(EmbeddingDimensionError, match="1024"):
        await client_bad.embed_query("robotics deal")


@pytest.mark.asyncio
async def test_semantic_search_endpoint_auth_validation_audit_and_tei_errors() -> None:
    repo = InMemoryGraphRepository(seed=True)
    verifier = OIDCTokenVerifierAdapter(settings=_auth_test_settings())
    app = create_app(repo=repo, token_verifier=verifier, require_auth=True)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 401 missing token
        res_unauth = await client.post("/api/accounts/semantic-search", json={"query": "Bajaj"})
        assert res_unauth.status_code == 401

        # 403 missing ckg:read scope
        tok_no_read = _make_dev_token(["ckg:steward"])
        res_forbidden = await client.post(
            "/api/accounts/semantic-search",
            json={"query": "Bajaj"},
            headers={"Authorization": f"Bearer {tok_no_read}"},
        )
        assert res_forbidden.status_code == 403

        # 422 invalid input / limit
        tok_read = _make_dev_token(["ckg:read"])
        res_bad_limit = await client.post(
            "/api/accounts/semantic-search",
            json={"query": "Bajaj", "limit": 99},
            headers={"Authorization": f"Bearer {tok_read}"},
        )
        assert res_bad_limit.status_code == 422

        # 200 valid authenticated request + audit log
        res_ok = await client.post(
            "/api/accounts/semantic-search",
            json={"query": "Bajaj", "limit": 5},
            headers={"Authorization": f"Bearer {tok_read}"},
        )
        assert res_ok.status_code == 200
        body = res_ok.json()
        assert body["query"] == "Bajaj"
        assert len(body["hits"]) >= 1
        events = app.state.audit_logger.list_events("tenant-demo")
        assert any(e.action == "account.semantic_search" and e.outcome == "allowed" for e in events)

        # 503 TEI unavailability (no raw exception leakage)
        class _FailingRepo(InMemoryGraphRepository):
            def semantic_search(self, query: str, auth: AuthContext, *, limit: int = 10) -> list[SemanticSearchHit]:
                raise httpx.ConnectError("secret-internal-host:8080 unreachable")

        app_fail = create_app(repo=_FailingRepo(seed=True), token_verifier=verifier, require_auth=True)
        async with AsyncClient(transport=ASGITransport(app=app_fail), base_url="http://test") as fail_client:
            res_503 = await fail_client.post(
                "/api/accounts/semantic-search",
                json={"query": "Bajaj"},
                headers={"Authorization": f"Bearer {tok_read}"},
            )
            assert res_503.status_code == 503
            assert "secret-internal-host" not in json.dumps(res_503.json())
