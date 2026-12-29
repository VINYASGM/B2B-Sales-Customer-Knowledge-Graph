"""Phase B3 RED tests: SCIM 2.0 router, ckg:admin gate, and territory stripping on offboarding."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.graph.contracts import AuthContext
from app.main import create_app


class _ScopedTokenVerifier:
    def __init__(self, scopes: list[str], roles: list[str]) -> None:
        self._scopes = scopes
        self._roles = roles

    def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
        if required_scope and required_scope not in self._scopes:
            from app.mcp.auth import InsufficientScopeError

            raise InsufficientScopeError(f"Missing scope: {required_scope}")
        return AuthContext(
            subject_id="scim-client",
            tenant_id="tenant-scim",
            roles=self._roles,
            scopes=self._scopes,
            is_admin="admin" in self._roles,
        )


@pytest.mark.asyncio
async def test_scim_router_requires_ckg_admin_scope() -> None:
    verifier = _ScopedTokenVerifier(scopes=["ckg:read"], roles=["rep"])
    app = create_app(token_verifier=verifier)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/scim/v2/Users",
            headers={"Authorization": "Bearer test-token"},
            json={
                "external_id": "u-denied",
                "user_name": "no@vendor.in",
                "display_name": "Denied User",
            },
        )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_scim_users_and_groups_crud_and_deprovision_strips_territories() -> None:
    verifier = _ScopedTokenVerifier(scopes=["ckg:admin", "ckg:read"], roles=["admin"])
    app = create_app(token_verifier=verifier)
    headers = {"Authorization": "Bearer admin-token"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post(
            "/scim/v2/Users",
            headers=headers,
            json={
                "external_id": "okta-u100",
                "user_name": "ananya@vendor.in",
                "display_name": "Ananya Rao",
                "role": "rep",
                "active": True,
                "territories": ["KA-BLR", "TN-MAA"],
            },
        )
        assert created.status_code == 201
        assert created.json()["territories"] == ["KA-BLR", "TN-MAA"]

        updated = await client.put(
            "/scim/v2/Users/okta-u100",
            headers=headers,
            json={
                "external_id": "okta-u100",
                "user_name": "ananya@vendor.in",
                "display_name": "Ananya Rao",
                "role": "manager",
                "active": True,
                "territories": ["KA-BLR"],
            },
        )
        assert updated.status_code == 200
        assert updated.json()["role"] == "manager"

        grp = await client.post(
            "/scim/v2/Groups",
            headers=headers,
            json={
                "external_id": "okta-g1",
                "display_name": "South Sales",
                "member_external_ids": ["okta-u100"],
            },
        )
        assert grp.status_code == 201
        assert grp.json()["member_external_ids"] == ["okta-u100"]

        grp_del = await client.delete("/scim/v2/Groups/okta-g1", headers=headers)
        assert grp_del.status_code == 200

        deleted = await client.delete("/scim/v2/Users/okta-u100", headers=headers)
        assert deleted.status_code == 200
        assert deleted.json()["active"] is False
        assert deleted.json()["territories"] == []
