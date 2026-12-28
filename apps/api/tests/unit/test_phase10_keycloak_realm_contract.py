"""Keycloak realm import contract tests for the bundled OIDC identity provider."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[4]
REALM_PATH = ROOT_DIR / "deploy" / "keycloak" / "realm-thinkgraph.json"

APP_ROLES = {"viewer", "rep", "manager", "steward", "admin"}
PRIVILEGED_SCOPES = {"ckg:steward", "ckg:draft:approve", "ckg:erasure", "ckg:scim"}


def _load_realm() -> dict[str, Any]:
    data = json.loads(REALM_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _web_client(realm: dict[str, Any]) -> dict[str, Any]:
    clients = [client for client in realm["clients"] if client["clientId"] == "ckg-web"]
    assert len(clients) == 1
    return clients[0]


def test_realm_defaults_users_to_viewer_without_seeded_identities() -> None:
    realm = _load_realm()

    assert realm["realm"] == "thinkgraph"
    assert realm["enabled"] is True
    assert realm["sslRequired"] == "external"
    assert realm["registrationAllowed"] is False
    assert realm.get("users", []) == []
    assert realm["revokeRefreshToken"] is True
    assert realm["refreshTokenMaxReuse"] == 0

    roles = {role["name"]: role for role in realm["roles"]["realm"]}
    assert APP_ROLES.issubset(roles)
    for app_role in APP_ROLES:
        assert roles[app_role]["composite"] is False

    default_role = realm["defaultRole"]
    assert default_role["name"] == "default-roles-thinkgraph"
    default_role_def = roles[default_role["name"]]
    assert default_role_def["composite"] is True
    composite_roles = set(default_role_def["composites"]["realm"])
    assert "viewer" in composite_roles
    assert composite_roles.isdisjoint({"rep", "manager", "steward", "admin"})


def test_web_client_is_public_pkce_with_exact_redirect_and_no_privileged_scopes() -> None:
    realm = _load_realm()
    web = _web_client(realm)

    assert web["protocol"] == "openid-connect"
    assert web["publicClient"] is True
    assert web["standardFlowEnabled"] is True
    assert web["implicitFlowEnabled"] is False
    assert web["directAccessGrantsEnabled"] is False
    assert web["serviceAccountsEnabled"] is False
    assert web["fullScopeAllowed"] is False
    assert "client.secret" not in web and "secret" not in web
    assert "clientAuthenticatorType" not in web or web["clientAuthenticatorType"] == "client-secret"
    assert web["attributes"]["pkce.code.challenge.method"] == "S256"

    assert web["redirectUris"] == ["https://localhost/auth/callback"]
    assert web["webOrigins"] == ["https://localhost"]
    assert all("*" not in uri for uri in web["redirectUris"])

    assert set(web["defaultClientScopes"]) == {"basic", "profile", "email", "ckg:read"}
    assert web["optionalClientScopes"] == []
    assigned = set(web["defaultClientScopes"]) | set(web["optionalClientScopes"])
    assert assigned.isdisjoint(PRIVILEGED_SCOPES)

    mappings = [mapping for mapping in realm.get("scopeMappings", []) if mapping.get("client") == "ckg-web"]
    assert len(mappings) == 1
    assert set(mappings[0]["roles"]) == APP_ROLES


def test_web_client_emits_roles_audience_and_admin_managed_tenant_claims() -> None:
    realm = _load_realm()
    web = _web_client(realm)
    mappers = {mapper["protocolMapper"]: mapper for mapper in web["protocolMappers"]}

    roles_mapper = mappers["oidc-usermodel-realm-role-mapper"]
    assert roles_mapper["config"]["claim.name"] == "roles"
    assert roles_mapper["config"]["access.token.claim"] == "true"
    assert roles_mapper["config"]["multivalued"] == "true"
    assert roles_mapper["config"]["usermodel.realmRoleMapping.rolePrefix"] == ""

    audience_mapper = mappers["oidc-audience-mapper"]
    assert audience_mapper["config"]["included.custom.audience"] == "ckg-api"
    assert audience_mapper["config"]["access.token.claim"] == "true"

    attribute_mappers = [
        mapper for mapper in web["protocolMappers"] if mapper["protocolMapper"] == "oidc-usermodel-attribute-mapper"
    ]
    by_claim = {mapper["config"]["claim.name"]: mapper for mapper in attribute_mappers}
    assert set(by_claim) == {"tenant_id", "territories"}
    assert by_claim["tenant_id"]["config"]["user.attribute"] == "tenant_id"
    assert by_claim["tenant_id"]["config"]["access.token.claim"] == "true"
    assert by_claim["territories"]["config"]["user.attribute"] == "territories"
    assert by_claim["territories"]["config"]["access.token.claim"] == "true"
    assert by_claim["territories"]["config"]["multivalued"] == "true"


def test_standard_oidc_scopes_emit_subject_profile_and_email_claims() -> None:
    realm = _load_realm()
    scopes = {scope["name"]: scope for scope in realm["clientScopes"]}

    basic_mappers = {mapper["protocolMapper"]: mapper for mapper in scopes["basic"]["protocolMappers"]}
    assert basic_mappers["oidc-sub-mapper"]["config"]["access.token.claim"] == "true"
    assert basic_mappers["oidc-usersessionmodel-note-mapper"]["config"]["claim.name"] == "auth_time"

    email_claims = {
        mapper["config"]["claim.name"]
        for mapper in scopes["email"]["protocolMappers"]
    }
    assert email_claims == {"email", "email_verified"}

    profile_claims = {
        mapper.get("config", {}).get("claim.name", mapper["protocolMapper"])
        for mapper in scopes["profile"]["protocolMappers"]
    }
    assert {
        "given_name",
        "family_name",
        "preferred_username",
        "oidc-full-name-mapper",
    }.issubset(profile_claims)


def test_tenant_claims_are_admin_managed_user_profile_attributes() -> None:
    realm = _load_realm()
    providers = realm["components"]["org.keycloak.userprofile.UserProfileProvider"]
    assert len(providers) == 1
    provider = providers[0]
    assert provider["providerId"] == "declarative-user-profile"

    profile = json.loads(provider["config"]["kc.user.profile.config"][0])
    assert profile["unmanagedAttributePolicy"] == "ADMIN_EDIT"
    attributes = {attribute["name"]: attribute for attribute in profile["attributes"]}
    for name, multivalued in (("tenant_id", False), ("territories", True)):
        attribute = attributes[name]
        assert attribute["multivalued"] is multivalued
        assert attribute["permissions"]["edit"] == ["admin"]
        assert "user" in attribute["permissions"]["view"]
        assert "admin" in attribute["permissions"]["view"]


def test_privileged_scopes_exist_for_delegated_clients_but_never_become_browser_defaults() -> None:
    realm = _load_realm()
    scopes = {scope["name"]: scope for scope in realm["clientScopes"]}
    assert {"ckg:read", "ckg:steward", "ckg:draft:approve", "mcp:tools:read"}.issubset(scopes)

    for name, scope in scopes.items():
        assert scope["protocol"] == "openid-connect"
        if name.startswith(("ckg:", "mcp:")):
            assert scope["attributes"]["include.in.token.scope"] == "true"
            assert scope["attributes"]["display.on.consent.screen"] == "false"

    assert not any("web" in str(scope.get("description", "")).lower() for name, scope in scopes.items() if name in PRIVILEGED_SCOPES)
