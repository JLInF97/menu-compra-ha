"""QA local de promoción estable y regresión beta; NO instala HA/Supervisor/HACS.

Las dos instancias SQLite/HTTP usan la MISMA fuente ACTUAL del checkout:
«stable» es el papel cuyo origen/datos/clave no deben tocarse y «beta» el de
la copia aislada; ninguna ejecuta una fuente histórica de esos canales.
Las respuestas HTTP 1.1.0 y 1.1.1b1 son fixtures explícitas, no código antiguo.
Se conserva el contrato SQL/JSON legado sin migrar ni renombrar datos.
No se crean listeners Telegram, automatizaciones ni módulos HA falsos globales;
la integración Core sigue siendo un único dominio, no dos componentes aislados.
"""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
from threading import Thread
import time
from types import SimpleNamespace

import aiohttp
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import httpx
from packaging.version import Version
import pytest
import uvicorn
import yaml

from app.main import create_app
from supervisor_fixture_app import FIXTURE_TOKEN, SupervisorFixture
from test_ha_support import api, pure_module
from tools.build_release import APP_VERSION, INTEGRATION_VERSION

ROOT = Path(__file__).resolve().parents[1]
STABLE_REPOSITORY = "https://github.com/JLInF97/menu-compra-ha"
BETA_REPOSITORY = STABLE_REPOSITORY + "#beta"
CSRF = {"X-Menu-Compra": "1"}
discovery = pure_module("discovery")


def get_hash_from_repository(name: str) -> str:
    """Generate a hash from repository."""
    key = name.lower().encode()
    return hashlib.sha1(key).hexdigest()[:8]


# Exact function above, independently fetched from Supervisor 2026.11.0:
# https://github.com/home-assistant/supervisor/blob/c1c6f0a754c0656eb1af189f11009f1cfc4b3e28/supervisor/store/utils.py#L13-L16
# repository.py:_create_custom passes the ENTIRE repository string to it,
# including #branch. This is a pinned upstream algorithm fixture, not app code.
STABLE_SLUG = get_hash_from_repository(STABLE_REPOSITORY) + "_menu_compra"
BETA_SLUG = get_hash_from_repository(BETA_REPOSITORY) + "_menu_compra"

# Persisted contract read from 03b79408fee8562c909741095574c51d86d99bc5.
# Intentionally independent of current db.TABLES / backup.COLUMNS constants.
LEGACY_COLUMNS = {
    "categories": ("id", "name", "sort_order", "is_frozen"),
    "supermarkets": ("id", "name"),
    "products": ("id", "name", "category_id", "supermarket_id", "unit", "notes", "price_cents", "active", "updated_at"),
    "price_history": ("id", "product_id", "supermarket_id", "price_cents", "recorded_at", "source", "supermarket_name_snapshot"),
    "dishes": ("id", "name", "notes"),
    "dish_ingredients": ("dish_id", "product_id", "quantity"),
    "menu_entries": ("id", "date", "slot", "text", "dish_id", "position"),
    "shopping_items": ("id", "product_id", "supermarket_id", "unit", "quantity", "checked", "note", "unit_price_cents"),
}


def eventually(check, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(0.01)
    raise AssertionError("El servidor/descubrimiento fixture no alcanzó el estado esperado")


@contextmanager
def tcp_app(app):
    """Actual app lifespan + HTTP, ephemeral loopback only; always stop it."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False, proxy_headers=False))
    thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        eventually(lambda: server.started)
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", headers=CSRF, timeout=5, trust_env=False) as client:
            yield client
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        sock.close()
        assert not thread.is_alive(), "No se pudo cerrar el servidor de prueba"


def request_json(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    response.raise_for_status()
    return response.json()


def announced(client):
    state = request_json(client, "GET", "/api/ha/status")
    return state if state["discovery_state"] == "announced" else None


def sql_snapshot(app, *, include_internal=True):
    """All domain rows/schema; optionally include SQLite's private sequences.

    Stable immutability includes sqlite_sequence. Comparing an import/restart
    excludes it: INSERT OR IGNORE of protected metadata legitimately advances
    AUTOINCREMENT, and JSON deliberately exports only application tables.
    """
    with app.state.database.connect() as connection:
        schema = [tuple(row) for row in connection.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")]
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        if not include_internal:
            tables = [table for table in tables if not table.startswith("sqlite_")]
        return {
            "version": connection.execute("PRAGMA user_version").fetchone()[0],
            "schema": schema,
            "tables": {table: [tuple(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY rowid')]
                       for table in tables},
        }


def assert_legacy_schema(app):
    with app.state.database.connect() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        assert tables == set(LEGACY_COLUMNS)
        for table, columns in LEGACY_COLUMNS.items():
            assert tuple(row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')) == columns
        assert not connection.execute("PRAGMA foreign_key_check").fetchall()


def seed_legacy_data(app, client):
    """HTTP business writes plus actual legacy recipe records in SQLite."""
    shop = request_json(client, "POST", "/api/supermarkets", json={"name": "Marca legado Ñ"})
    product = request_json(client, "POST", "/api/products", json={
        "name": "Café legado", "category_id": 1, "supermarket_id": shop["id"],
        "unit": "kg", "notes": "Nota histórica sin renombrar", "price_cents": 367})
    request_json(client, "POST", "/api/shopping/quick-add", json={
        "name": product["name"], "product_id": product["id"], "quantity": "2.5"})
    with app.state.database.connect(write=True) as connection:
        dish_id = connection.execute("INSERT INTO dishes(name,notes) VALUES(?,?)", ("Receta antigua", "Conservar")).lastrowid
        connection.execute("INSERT INTO dish_ingredients(dish_id,product_id,quantity) VALUES(?,?,?)",
                           (dish_id, product["id"], "0.25"))
        connection.execute("INSERT INTO menu_entries(date,slot,text,dish_id,position) VALUES(?,?,?,?,?)",
                           ("2026-11-16", "lunch", "Plato legado", dish_id, 0))
    assert_legacy_schema(app)
    return product


def announcement_from(fixture):
    with fixture.lock:
        assert len(fixture.announcements) == 1
        payload = copy.deepcopy(next(iter(fixture.announcements.values())))
        assert fixture.requests
        assert all(record[3] == "Bearer " + FIXTURE_TOKEN for record in fixture.requests)
        # The app only asks for its own identity and publishes discovery. It does
        # not create HA automations or subscribe to any Telegram bot itself.
        assert all((method == "GET" and path == "/addons/self/info")
                   or (method == "POST" and path == "/discovery")
                   or (method == "DELETE" and path.startswith("/discovery/"))
                   for method, path, *_ in fixture.requests)
    return SimpleNamespace(service=payload["service"], addon=fixture.slug, config=payload["config"])


async def canonical_health_checks(instances):
    """Real BridgeClient + current stable HTTP; both channel origins via DNS."""
    mapping = {record.config["base_url"].split("//", 1)[1].split(":", 1)[0]:
               int(str(client.base_url).rstrip("/").rsplit(":", 1)[1])
               for record, client, _ in instances}

    class LoopbackOriginsFixture(aiohttp.abc.AbstractResolver):
        async def resolve(self, host, port=0, family=socket.AF_INET):
            assert host in mapping and port == 8099
            return [{"hostname": host, "host": "127.0.0.1", "port": mapping[host],
                     "family": socket.AF_INET, "proto": 0, "flags": 0}]

        async def close(self):
            pass

    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(resolver=LoopbackOriginsFixture()), trust_env=False) as session:
        for record, _, token in instances:
            parsed = discovery.parse_discovery(record.service, record.addon, record.config)
            assert parsed.api_key == token
            assert token not in repr(parsed)
            health = await api.BridgeClient(session, parsed.base_url, token).health()
            assert health == {"status": "ok", "version": APP_VERSION}


def test_beta_metadata_keeps_install_contract_without_extra_privileges():
    config = yaml.safe_load((ROOT / "menu_compra/config.yaml").read_text(encoding="utf-8"))
    beta = Version(APP_VERSION).is_prerelease
    assert config["name"] == config["panel_title"] == ("Menú y Compra (beta)" if beta else "Menú y Compra")
    assert config["version"] == APP_VERSION
    assert config["stage"] == ("experimental" if beta else "stable")
    assert config["url"] == (BETA_REPOSITORY if beta else STABLE_REPOSITORY)
    assert config["slug"] == "menu_compra"
    assert config["options"] == config["schema"] == {}
    assert config["environment"] == {"MENU_COMPRA_DATA_DIR": "/data"}
    assert config["ingress"] is True and config["ingress_port"] == 8099
    assert config["panel_admin"] is False and config["backup"] == "cold"
    assert config["discovery"] == ["menu_compra"]
    assert config["arch"] == ["aarch64", "amd64"]
    assert config["init"] is True and config["timeout"] == 30
    assert config["startup"] == "application" and config["boot"] == "auto"
    # Exact baseline key set catches even an unexpected privilege not listed here.
    assert set(config) == {
        "name", "version", "slug", "url", "description", "arch", "startup", "boot", "stage", "init", "timeout",
        "ingress", "ingress_port", "panel_icon", "panel_title", "panel_admin", "backup", "discovery", "environment", "options", "schema",
    }
    for key in ("ports", "host_network", "homeassistant_api", "hassio_api", "hassio_role", "privileged", "full_access", "map"):
        assert key not in config
    repository = yaml.safe_load((ROOT / "repository.yaml").read_text(encoding="utf-8"))
    assert repository["name"] == config["name"]
    assert repository["url"] == config["url"]


def test_single_hacs_component_current_manifest_and_real_local_validator():
    manifest = json.loads((ROOT / "custom_components/menu_compra/manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == "menu_compra" and manifest["name"] == "Menú y Compra"
    assert manifest["version"] == INTEGRATION_VERSION
    version = Version(manifest["version"])
    assert str(version) == INTEGRATION_VERSION
    assert version.release == (1, 3, 0) and version.pre in (("b", 2), None)
    assert not version.local and not version.is_devrelease and not version.is_postrelease
    assert version > Version("1.2.1") > Version("1.2.1b1") > Version("1.2.0")
    app_version = Version(yaml.safe_load((ROOT / "menu_compra/config.yaml").read_text(encoding="utf-8"))["version"])
    assert app_version.is_prerelease == Version(INTEGRATION_VERSION).is_prerelease
    assert app_version > Version("1.1.1") > Version("1.1.1b1") > Version("1.1.0")
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["content_in_root"] is False and hacs["zip_release"] is False
    components = sorted(path.name for path in (ROOT / "custom_components").iterdir()
                        if path.is_dir() and path.name != "__pycache__")
    assert components == ["menu_compra"]  # Not an assertion of Core isolation.
    spec = importlib.util.spec_from_file_location("_stable_promotion_qa_hacs_check", ROOT / "tools/check_hacs.py")
    assert spec is not None and spec.loader is not None
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    report = checker.check(ROOT)
    assert report["integration_version"] == manifest["version"]
    assert report["component_path"] == "custom_components/menu_compra"
    assert report["app_installed"] is False and report["blueprint_installed"] is False


def test_repository_branch_identity_uses_pinned_supervisor_sha1_algorithm():
    assert get_hash_from_repository(STABLE_REPOSITORY) == "1872afc9"
    assert get_hash_from_repository(BETA_REPOSITORY) == "04d23e60"
    assert STABLE_SLUG == "1872afc9_menu_compra"
    assert BETA_SLUG == "04d23e60_menu_compra"
    assert STABLE_SLUG != BETA_SLUG
    for repository, slug in ((STABLE_REPOSITORY, STABLE_SLUG), (BETA_REPOSITORY, BETA_SLUG)):
        assert slug == get_hash_from_repository(repository.upper()) + "_menu_compra"
        parsed = discovery.parse_discovery("menu_compra", slug, {
            "base_url": f"http://{slug.replace('_', '-')}:8099", "api_key": "x" * 43, "protocol_version": 1})
        assert parsed.slug == slug
    assert BETA_SLUG.split("_", 1)[0] != get_hash_from_repository(BETA_REPOSITORY.split("#", 1)[0])


def test_current_source_stable_beta_roles_import_rotate_restart_independent_sqlite_and_keys(tmp_path):
    before_ha = {name: module for name, module in sys.modules.items()
                 if name == "homeassistant" or name.startswith("homeassistant.")}
    stable_dir, beta_dir = tmp_path / "stable-data", tmp_path / "beta-data"
    with SupervisorFixture(slug=STABLE_SLUG) as stable_supervisor, SupervisorFixture(slug=BETA_SLUG) as beta_supervisor:
        stable = create_app(stable_dir, development=True, supervisor_transport=stable_supervisor.transport())
        beta = create_app(beta_dir, development=True, supervisor_transport=beta_supervisor.transport())
        with tcp_app(stable) as stable_http:
            eventually(lambda: announced(stable_http))
            stable_token = request_json(stable_http, "POST", "/api/ha/token")["token"]
            seed_legacy_data(stable, stable_http)
            original = sql_snapshot(stable)
            original_domain = sql_snapshot(stable, include_internal=False)
            assert all(original["tables"][table] for table in LEGACY_COLUMNS)
            stable_private = (stable_dir / "ha_bridge.json").read_bytes()
            exported = request_json(stable_http, "GET", "/api/backup")
            original_export = copy.deepcopy(exported)
            stable_record = announcement_from(stable_supervisor)
            with tcp_app(beta) as beta_http:
                eventually(lambda: announced(beta_http))
                assert stable.state.database.path != beta.state.database.path
                beta_token = request_json(beta_http, "POST", "/api/ha/token")["token"]
                assert beta_token != stable_token
                assert sql_snapshot(beta)["tables"]["products"] == []
                assert request_json(beta_http, "GET", "/api/backup")["tables"] != exported["tables"]
                result = request_json(beta_http, "POST", "/api/restore", json=exported)
                assert result["restored"] is True
                assert exported == original_export
                assert sql_snapshot(stable) == original
                assert sql_snapshot(beta, include_internal=False) == original_domain
                assert_legacy_schema(beta)
                assert request_json(beta_http, "POST", "/api/ha/token")["token"] == beta_token
                beta_export = request_json(beta_http, "GET", "/api/backup")
                assert set(beta_export) == {"format", "version", "exported_at", "tables"}
                assert set(beta_export["tables"]) == set(LEGACY_COLUMNS)
                serialized = json.dumps([exported, beta_export])
                assert stable_token not in serialized and beta_token not in serialized
                assert "api_key" not in serialized and "ha_bridge" not in serialized
                for client, own, other in ((stable_http, stable_token, beta_token), (beta_http, beta_token, stable_token)):
                    assert client.get("/bridge/v1/health", headers={"Authorization": "Bearer " + own}).status_code == 200
                    assert client.get("/bridge/v1/health", headers={"Authorization": "Bearer " + other}).status_code == 401
                beta_record = announcement_from(beta_supervisor)
                records = discovery.parse_discoveries([stable_record, beta_record])
                assert {record.slug for record in records} == {STABLE_SLUG, BETA_SLUG}
                asyncio.run(canonical_health_checks([(stable_record, stable_http, stable_token), (beta_record, beta_http, beta_token)]))
                rotated = request_json(beta_http, "POST", "/api/ha/rotate")["token"]
                assert rotated not in {beta_token, stable_token}
                eventually(lambda: announced(beta_http))
                assert announcement_from(beta_supervisor).config["api_key"] == rotated
                assert beta_http.get("/bridge/v1/health", headers={"Authorization": "Bearer " + beta_token}).status_code == 401
                # A write after importing the COPY must only affect beta.
                request_json(beta_http, "POST", "/api/shopping/quick-add", json={"name": "Solo beta", "quantity": 1})
                changed_beta = sql_snapshot(beta, include_internal=False)
                assert changed_beta != original_domain
                assert sql_snapshot(stable) == original
            assert beta.state.supervisor_discovery.task.done()
            restarted = create_app(beta_dir, development=True, supervisor_transport=beta_supervisor.transport())
            with tcp_app(restarted) as beta_http:
                eventually(lambda: announced(beta_http))
                assert request_json(beta_http, "POST", "/api/ha/token")["token"] == rotated
                assert sql_snapshot(restarted, include_internal=False) == changed_beta
                for obsolete in (beta_token, stable_token):
                    assert beta_http.get("/bridge/v1/health", headers={"Authorization": "Bearer " + obsolete}).status_code == 401
                asyncio.run(canonical_health_checks([
                    (stable_record, stable_http, stable_token), (announcement_from(beta_supervisor), beta_http, rotated)]))
                assert sql_snapshot(stable) == original
                assert (stable_dir / "ha_bridge.json").read_bytes() == stable_private
                assert request_json(stable_http, "POST", "/api/ha/token")["token"] == stable_token
                assert stable_http.get("/bridge/v1/health", headers={"Authorization": "Bearer " + rotated}).status_code == 401
                backup_after_rotation = request_json(beta_http, "GET", "/api/backup")
                assert all(secret not in json.dumps(backup_after_rotation) for secret in (stable_token, beta_token, rotated))
            assert restarted.state.supervisor_discovery.task.done()
        assert stable.state.supervisor_discovery.task.done()
    assert before_ha == {name: module for name, module in sys.modules.items()
                         if name == "homeassistant" or name.startswith("homeassistant.")}


@pytest.mark.parametrize("slug", [STABLE_SLUG, BETA_SLUG], ids=["stable-origin-fixture", "beta-origin-fixture"])
def test_both_origins_preserve_production_ingress_bridge_auth_and_csrf(tmp_path, slug):
    with SupervisorFixture(slug=slug) as supervisor:
        app = create_app(tmp_path, development=False, supervisor_transport=supervisor.transport())
        with TestClient(app, client=("172.30.32.2", 1000), headers=CSRF) as ingress:
            state = eventually(lambda: announced(ingress))
            assert state["base_url"] == f"http://{slug.replace('_', '-')}:8099"
            token = request_json(ingress, "POST", "/api/ha/token")["token"]
            assert ingress.post("/api/ha/rotate", headers={"X-Menu-Compra": ""}).status_code == 403
            # Bare client shares the active lifespan: do not start a second
            # discovery worker for the same app while simulating Core's peer.
            core = TestClient(app, client=("172.30.32.1", 1000))
            try:
                headers = {"Authorization": "Bearer " + token, "X-Forwarded-For": "172.30.32.2"}
                for path in ("/", "/api/bootstrap", "/api/backup", "/api/ha/status"):
                    assert core.get(path, headers=headers).status_code == 403
                assert core.get("/bridge/v1/health", headers=headers).status_code == 200
                assert core.get("/bridge/v1/health").status_code == 401
                assert core.get("/bridge/v1/backup", headers=headers).status_code == 404
                assert core.post("/bridge/v1/restore", json={}, headers=headers).status_code == 404
            finally:
                core.close()
            assert announcement_from(supervisor).config["api_key"] == token


@pytest.mark.parametrize("version,accepted", [
    ("1.1.0", True),  # Previous stable health fixture, not old source.
    ("1.1.1b1", True),  # Keep beta health compatibility after promotion.
    ("1.1.1", True),  # Promoted stable health fixture.
    ("1.1.2b1", True), ("1.1.2b2", True), ("1.1.2", True),
    ("9.0.0", False), ("1.1.2b3", False), ("v1.1.2b1", False), ("1.1.2b1+local", False), ("1.1.1b2", False),
    ("1.1.1b", False), ("v1.1.1b1", False), ("1.1.1b1\n", False),
    ("1.1.1b1+attacker", False), ("1.1.1-unknown", False),
    (None, False), (True, False), ([], False), ({}, False),
])
def test_real_bridge_client_health_explicit_version_http_fixture(version, accepted):
    fixture_app = FastAPI()
    seen = []
    token = "explicit-health-fixture-" + "x" * 43

    @fixture_app.get("/bridge/v1/health")
    async def health_fixture(request: Request):
        seen.append((request.method, request.url.path, request.headers.get("Authorization")))
        return {"status": "ok", "version": version}

    with tcp_app(fixture_app) as endpoint:
        async def check():
            async with aiohttp.ClientSession(trust_env=False) as session:
                client = api.BridgeClient(session, str(endpoint.base_url), token)
                if accepted:
                    assert (await client.health())["version"] == version
                else:
                    with pytest.raises(api.BridgeError) as caught:
                        await client.health()
                    assert token not in str(caught.value)
        asyncio.run(check())
    assert seen == [("GET", "/bridge/v1/health", "Bearer " + token)]
