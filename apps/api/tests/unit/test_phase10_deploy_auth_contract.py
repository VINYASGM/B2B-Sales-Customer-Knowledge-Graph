"""Bundled Keycloak deployment and production auth wiring contract tests."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings

ROOT_DIR = Path(__file__).resolve().parents[4]
DEPLOY_DIR = ROOT_DIR / "deploy"
COMPOSE_PATH = DEPLOY_DIR / "docker-compose.yml"
ENV_EXAMPLE_PATH = DEPLOY_DIR / ".env.example"
CADDYFILE_PATH = DEPLOY_DIR / "Caddyfile"
DOCKERFILE_WEB_PATH = DEPLOY_DIR / "Dockerfile.web"

FIXTURE_ENV = {
    "ENVIRONMENT": "production",
    "PUBLIC_ORIGIN": "https://localhost",
    "POSTGRES_DB": "ckg",
    "POSTGRES_OWNER_USER": "ckg_owner",
    "POSTGRES_OWNER_PASSWORD": "fixture-owner-password-strong",
    "CKG_APP_USER": "ckg_app",
    "CKG_APP_PASSWORD": "fixture-app-password-strong",
    "AUDIT_HMAC_SECRET": "fixture-audit-hmac-secret-32chars-strong!",
    "KEYCLOAK_DB": "keycloak",
    "KEYCLOAK_DB_USER": "keycloak",
    "KEYCLOAK_DB_PASSWORD": "fixture-keycloak-db-password-strong",
    "KEYCLOAK_ADMIN_USERNAME": "admin",
    "KEYCLOAK_ADMIN_PASSWORD": "fixture-keycloak-admin-password-strong",
    "OIDC_ISSUER": "https://localhost/realms/thinkgraph",
    "OIDC_AUDIENCE": "ckg-api",
    "OIDC_JWKS_URL": "http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs",
    "OIDC_DEV_STUB_ENABLED": "false",
}


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


@pytest.fixture(scope="module")
def compose(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    if shutil.which("docker") is None:
        pytest.skip("docker CLI is required to render Compose config")
    env_file = tmp_path_factory.mktemp("compose") / ".env.fixture"
    env_file.write_text(
        "".join(f"{key}={value}\n" for key, value in FIXTURE_ENV.items()),
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            "docker",
            "compose",
            "--env-file",
            str(env_file),
            "-f",
            str(COMPOSE_PATH),
            "config",
            "--format",
            "json",
        ],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert isinstance(data, dict)
    return data


def test_compose_adds_internal_keycloak_and_database_without_host_ports(compose: dict[str, Any]) -> None:
    services = compose["services"]
    assert {"keycloak", "keycloak-db"}.issubset(services)

    keycloak = services["keycloak"]
    keycloak_db = services["keycloak-db"]
    assert keycloak["image"].startswith("quay.io/keycloak/keycloak:26.")
    assert keycloak_db["image"].startswith("postgres:17")
    for service_name, service in (("keycloak", keycloak), ("keycloak-db", keycloak_db)):
        assert not service.get("ports"), f"{service_name} must not publish host ports"
        assert set(service["networks"]) == {"ckg_internal"}
        assert "healthcheck" in service

    command = keycloak["command"]
    command_items = command if isinstance(command, list) else command.split()
    assert command_items[0] == "start"
    assert "--import-realm" in command_items
    assert "start-dev" not in command_items
    assert keycloak["depends_on"]["keycloak-db"]["condition"] == "service_healthy"

    env = keycloak["environment"]
    assert env["KC_DB"] == "postgres"
    assert env["KC_DB_URL_HOST"] == "keycloak-db"
    assert env["KC_DB_PASSWORD"] == FIXTURE_ENV["KEYCLOAK_DB_PASSWORD"]
    assert env["KC_HOSTNAME"] == "https://localhost"
    assert env["KC_HTTP_ENABLED"] == "true"
    assert env["KC_PROXY_HEADERS"] == "xforwarded"
    assert env["KC_HEALTH_ENABLED"] == "true"
    assert env["KC_BOOTSTRAP_ADMIN_PASSWORD"] == FIXTURE_ENV["KEYCLOAK_ADMIN_PASSWORD"]

    import_mounts = [
        mount
        for mount in keycloak["volumes"]
        if isinstance(mount, dict)
        and mount.get("target") == "/opt/keycloak/data/import/realm-thinkgraph.json"
    ]
    assert len(import_mounts) == 1
    assert import_mounts[0]["read_only"] is True
    assert "keycloak_db_data" in compose["volumes"]


def test_api_and_worker_fail_closed_against_internal_keycloak_jwks(compose: dict[str, Any]) -> None:
    services = compose["services"]
    api = services["api"]
    worker = services["worker"]
    assert "env_file" not in api
    assert "env_file" not in worker

    api_env = api["environment"]
    expected_jwks = FIXTURE_ENV["OIDC_JWKS_URL"]
    assert api_env["ENVIRONMENT"] == "production"
    assert api_env["AIRGAPPED_MODE"] == "true"
    assert api_env["OIDC_DEV_STUB_ENABLED"] == "false"
    assert api_env["OIDC_ISSUER"] == "https://localhost/realms/thinkgraph"
    assert api_env["OIDC_AUDIENCE"] == "ckg-api"
    assert api_env["OIDC_JWKS_URL"] == expected_jwks
    assert api_env["AUDIT_HMAC_SECRET"] == FIXTURE_ENV["AUDIT_HMAC_SECRET"]
    assert "OIDC_DEV_STUB_SECRET" not in api_env
    assert api["depends_on"]["keycloak"]["condition"] == "service_healthy"

    worker_env = worker["environment"]
    assert worker_env["ENVIRONMENT"] == "production"
    assert worker_env["OIDC_DEV_STUB_ENABLED"] == "false"
    assert worker_env["OIDC_JWKS_URL"] == expected_jwks

    for service_env in (api_env, worker_env):
        for forbidden in ("KEYCLOAK_ADMIN_PASSWORD", "KEYCLOAK_DB_PASSWORD", "POSTGRES_OWNER_PASSWORD"):
            assert forbidden not in service_env


def test_web_build_args_wire_oidc_and_disable_dev_stub_by_default(compose: dict[str, Any]) -> None:
    web = compose["services"]["web"]
    assert "env_file" not in web
    args = web["build"]["args"]
    assert args["NEXT_PUBLIC_OIDC_ISSUER"] == "https://localhost/realms/thinkgraph"
    assert args["NEXT_PUBLIC_OIDC_CLIENT_ID"] == "ckg-web"
    assert args["NEXT_PUBLIC_OIDC_REDIRECT_URI"] == "https://localhost/auth/callback"
    assert args["NEXT_PUBLIC_OIDC_AUDIENCE"] == "ckg-api"
    assert args["NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED"] == "false"
    assert "KEYCLOAK_ADMIN_PASSWORD" not in json.dumps(web)
    assert "OIDC_DEV_STUB_SECRET" not in json.dumps(web)


def test_env_example_is_production_keycloak_template_not_dev_stub_template() -> None:
    values = _parse_env_file(ENV_EXAMPLE_PATH)
    assert values["ENVIRONMENT"] == "production"
    assert values["AIRGAPPED_MODE"] == "true"
    assert values["PUBLIC_ORIGIN"] == "https://localhost"
    assert values["OIDC_ISSUER"] == "https://localhost/realms/thinkgraph"
    assert values["OIDC_AUDIENCE"] == "ckg-api"
    assert values["OIDC_JWKS_URL"] == "http://keycloak:8080/realms/thinkgraph/protocol/openid-connect/certs"
    assert values["OIDC_DEV_STUB_ENABLED"] == "false"
    assert "OIDC_DEV_STUB_SECRET" not in values
    assert values["KEYCLOAK_DB"] == "keycloak"
    assert values["KEYCLOAK_DB_USER"] == "keycloak"

    for secret_key in (
        "POSTGRES_OWNER_PASSWORD",
        "CKG_APP_PASSWORD",
        "AUDIT_HMAC_SECRET",
        "KEYCLOAK_DB_PASSWORD",
        "KEYCLOAK_ADMIN_PASSWORD",
    ):
        value = values[secret_key]
        assert value
        assert any(marker in value.lower() for marker in ("replace_with", "change_me", "replace-with"))

    with pytest.raises(ValidationError, match="AUDIT_HMAC_SECRET"):
        Settings(
            environment="production",
            oidc_dev_stub_enabled=False,
            oidc_jwks_url=values["OIDC_JWKS_URL"],
            audit_hmac_secret=values["AUDIT_HMAC_SECRET"],
        )


def test_caddy_routes_keycloak_discovery_and_assets_without_admin_console() -> None:
    caddyfile = CADDYFILE_PATH.read_text(encoding="utf-8")
    assert "path /realms/* /resources/* /js/*" in caddyfile
    assert "reverse_proxy keycloak:8080" in caddyfile
    assert "header_up X-Forwarded-Proto {scheme}" in caddyfile
    assert "header_up X-Forwarded-Host {host}" in caddyfile
    assert "/admin" not in caddyfile

    dockerfile = DOCKERFILE_WEB_PATH.read_text(encoding="utf-8")
    for arg in (
        "NEXT_PUBLIC_OIDC_ISSUER",
        "NEXT_PUBLIC_OIDC_CLIENT_ID",
        "NEXT_PUBLIC_OIDC_REDIRECT_URI",
        "NEXT_PUBLIC_OIDC_AUDIENCE",
        "NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED",
    ):
        assert f"ARG {arg}" in dockerfile
    assert "ARG NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED=false" in dockerfile
