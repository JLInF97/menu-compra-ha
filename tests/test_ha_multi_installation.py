"""Origin-isolated Core flow AST tests, plus actual BridgeClient/backend TCP.

Reuse the explicitly local HA method/selector fixtures, never global HA stubs.
These are not a running Home Assistant or Supervisor installation.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import socket
from types import SimpleNamespace

import pytest

from test_ha_auto_setup import (
    KEY, NEW_KEY, announcement, app_from, entry_fixture,
    flow_fixture as flow_fixture,
)
from test_ha_support import aiohttp, api, real_backend
from test_ha_support import anyio_backend as anyio_backend

STABLE = "1872afc9_menu_compra"
BETA = "012abcde_menu_compra"


def load_flow_helpers(fixture):
    """Extend the existing AST loader's namespace, not HA's global modules.

    test_ha_auto_setup currently exposes flow_fixture (no standalone loader).
    Its old unique-ID assertion assumed one entry total; model Core's actual
    unique-ID collision check instead so multiple independent origins can run.
    """
    fixture.ns["normalize_url"] = api.normalize_url

    def check_unique_id():
        assert all(entry.unique_id != fixture.flow.unique_id for entry in fixture.flow.entries)

    fixture.flow._abort_if_unique_id_configured = check_unique_id
    original = fixture.ns["BridgeClient"]
    fixture.state.version = "1.1.1b1"

    class VersionHealthFixture(original):
        async def health(self):
            result = await super().health()
            return {**result, "version": fixture.state.version}

    fixture.ns["BridgeClient"] = VersionHealthFixture
    return fixture


@pytest.fixture
def multi(flow_fixture):
    return load_flow_helpers(flow_fixture)


def make_entry(slug=STABLE, *, legacy=True, managed=True):
    entry = entry_fixture(app_from(announcement(slug)), managed=managed)
    entry.entry_id = "entry-" + slug
    entry.unique_id = "menu_compra" if legacy else "menu_compra:" + slug
    return entry


def install_created(flow, result):
    entry = SimpleNamespace(entry_id="created-" + flow.unique_id, unique_id=flow.unique_id,
        data=copy.deepcopy(result["data"]), options={}, update_listeners=("listener",), source="user")
    flow.entries.append(entry)
    return entry


@pytest.mark.anyio
@pytest.mark.parametrize("step", ["user", "automatic", "hassio", "manual"])
async def test_second_origin_creates_independent_entry_without_touching_stable(multi, step):
    f = multi
    stable = make_entry()
    before = copy.deepcopy(stable)
    f.flow.entries = [stable]
    f.state.records = [announcement(BETA, key=NEW_KEY)]
    if step == "hassio":
        record = f.state.records[0]
        result = await f.flow.async_step_hassio(SimpleNamespace(slug=record.addon, config=record.config))
    elif step == "manual":
        result = await f.flow.async_step_manual({"base_url": "http://manual-beta:8099/", "api_key": NEW_KEY})
    else:
        result = await getattr(f.flow, "async_step_" + step)()
    assert result["type"] == "create_entry"
    assert result["data"]["api_key"] == NEW_KEY
    assert result["data"]["telegram_event_entity"] == "" and result["data"]["allowed_chats"] == []
    assert stable == before and not f.flow.updated and not f.flow.reloaded
    assert len(f.state.health_calls) == 1
    assert KEY not in result["title"] and NEW_KEY not in result["title"]
    assert "http" not in result["title"]
    if step == "manual":
        origin = "http://manual-beta:8099"
        assert f.flow.unique_id == "menu_compra:manual:" + sha256(origin.encode()).hexdigest()
        assert result["title"] == "Menú y Compra (manual)"
    else:
        assert f.flow.unique_id == "menu_compra:" + BETA
        assert result["title"] == f"Menú y Compra Beta ({BETA})"


@pytest.mark.anyio
@pytest.mark.parametrize("step", ["user", "automatic", "hassio"])
async def test_all_apps_require_explicit_selection_even_with_existing_stable(multi, step):
    f = multi
    stable = make_entry()
    f.flow.entries = [stable]
    f.state.records = [announcement(STABLE), announcement(BETA)]
    if step == "hassio":
        record = f.state.records[0]
        result = await f.flow.async_step_hassio(SimpleNamespace(slug=record.addon, config=record.config))
    else:
        result = await getattr(f.flow, "async_step_" + step)()
    assert result["step_id"] == "select_app" and not f.state.health_calls
    assert result["data_schema"]({"app_slug": BETA}) == {"app_slug": BETA}
    f.state.records[1] = announcement(BETA, key=NEW_KEY)
    result = await f.flow.async_step_select_app({"app_slug": BETA})
    assert result["type"] == "create_entry" and result["data"]["api_key"] == NEW_KEY
    assert f.state.health_calls == [(f"http://{BETA.replace('_', '-')}:8099", NEW_KEY)]
    assert stable.data["api_key"] == KEY


@pytest.mark.anyio
@pytest.mark.parametrize("slug", [STABLE, BETA])
@pytest.mark.parametrize("step", ["user", "reauth", "reconfigure"])
async def test_rotation_updates_only_same_origin_preserving_ids_options_and_chats(multi, slug, step):
    f = multi
    stable, beta = make_entry(), make_entry(BETA, legacy=False)
    target = stable if slug == STABLE else beta
    other = beta if slug == STABLE else stable
    before_target, before_other = copy.deepcopy(target), copy.deepcopy(other)
    f.flow.entries = [other, target]  # The target deliberately is NOT entries[0].
    f.flow._get_reauth_entry = f.flow._get_reconfigure_entry = lambda: target
    f.state.records = [announcement(slug, key=NEW_KEY)]
    if step == "reauth":
        result = await f.flow.async_step_reauth(target.data)
    else:
        result = await getattr(f.flow, "async_step_" + step)()
    assert result == {"type": "abort", "reason": "automatic_updated"}
    assert f.flow.updated == [target.entry_id] and other == before_other
    assert target.unique_id == before_target.unique_id
    assert target.entry_id == before_target.entry_id
    assert target.data["api_key"] == target.options["api_key"] == NEW_KEY
    for name in ("allowed_chats", "telegram_event_entity", "custom_data"):
        assert target.data[name] == before_target.data[name]
    for name in ("allowed_chats", "telegram_event_entity", "custom_option"):
        assert target.options[name] == before_target.options[name]


@pytest.mark.anyio
@pytest.mark.parametrize("during_health", [False, True])
async def test_ambiguous_matching_entries_fail_closed(multi, during_health):
    f = multi
    stable = make_entry()
    first, duplicate = make_entry(BETA, legacy=False), make_entry(BETA, managed=False)
    duplicate.entry_id = "duplicate"
    f.flow.entries = [stable, first] if during_health else [stable, first, duplicate]
    before = copy.deepcopy(f.flow.entries)
    original = f.ns["BridgeClient"]

    class AmbiguousHealthFixture(original):
        async def health(self):
            result = await super().health()
            f.flow.entries.append(duplicate)
            return result

    if during_health:
        f.ns["BridgeClient"] = AmbiguousHealthFixture
    f.state.records = [announcement(BETA, key=NEW_KEY)]
    result = await f.flow.async_step_user()
    assert result == {"type": "abort", "reason": "invalid_discovery"}
    assert f.flow.entries[:len(before)] == before and not f.flow.updated
    assert len(f.state.health_calls) == int(during_health)


@pytest.mark.anyio
@pytest.mark.parametrize("race_at", ["health", "unique_id"])
async def test_last_entry_race_deduplicates_same_origin_and_leaves_stable(multi, race_at):
    f = multi
    stable = make_entry()
    before = copy.deepcopy(stable)
    beta = make_entry(BETA, legacy=False)
    f.flow.entries = [stable]
    f.state.records = [announcement(BETA, key=NEW_KEY)]
    original = f.ns["BridgeClient"]

    class ConcurrentHealthFixture(original):
        async def health(self):
            result = await super().health()
            if race_at == "health":
                f.flow.entries.append(beta)
            return result

    f.ns["BridgeClient"] = ConcurrentHealthFixture
    original_set = f.flow.async_set_unique_id

    async def concurrent_unique(value):
        await original_set(value)
        f.flow.entries.append(beta)

    if race_at == "unique_id":
        f.flow.async_set_unique_id = concurrent_unique
    result = await f.flow.async_step_user()
    assert result["reason"] == "automatic_updated"
    assert f.flow.entries == [stable, beta] and stable == before
    assert f.flow.updated == [beta.entry_id] and beta.options["api_key"] == NEW_KEY


@pytest.mark.anyio
async def test_unrelated_entry_appearing_during_health_does_not_block_creation(multi):
    f = multi
    stable = make_entry()
    original = f.ns["BridgeClient"]

    class ConcurrentOtherOriginFixture(original):
        async def health(self):
            result = await super().health()
            f.flow.entries.append(stable)
            return result

    f.ns["BridgeClient"] = ConcurrentOtherOriginFixture
    f.state.records = [announcement(BETA)]
    result = await f.flow.async_step_user()
    assert result["type"] == "create_entry" and f.flow.unique_id == "menu_compra:" + BETA
    assert not f.flow.updated


@pytest.mark.anyio
@pytest.mark.parametrize("mutate", ["url", "slug", "remove"])
async def test_target_changed_during_health_cannot_be_replaced(multi, mutate):
    f = multi
    beta = make_entry(BETA, legacy=False)
    f.flow.entries = [beta]
    original = f.ns["BridgeClient"]

    class ChangedEntryFixture(original):
        async def health(self):
            result = await super().health()
            if mutate == "url":
                beta.data["base_url"] = "http://another:8099"
            elif mutate == "slug":
                beta.data["app_slug"] = STABLE
            else:
                f.flow.entries.remove(beta)
            return result

    f.ns["BridgeClient"] = ChangedEntryFixture
    f.state.records = [announcement(BETA, key=NEW_KEY)]
    result = await f.flow.async_step_user()
    assert result["reason"] in ("different_installation", "invalid_discovery")
    assert beta.data["api_key"] == KEY and not f.flow.updated


@pytest.mark.anyio
@pytest.mark.parametrize("phase", ["before", "health", "unique_id"])
async def test_manual_normalized_origin_duplicate_is_never_created(multi, phase):
    f = multi
    stable = make_entry()
    duplicate = make_entry(BETA, legacy=False, managed=False)
    duplicate.data["base_url"] = "http://manual-beta:8099/"
    f.flow.entries = [stable, duplicate] if phase == "before" else [stable]
    before = copy.deepcopy(stable)
    original = f.ns["BridgeClient"]

    class ConcurrentManualFixture(original):
        async def health(self):
            result = await super().health()
            if phase == "health":
                f.flow.entries.append(duplicate)
            return result

    f.ns["BridgeClient"] = ConcurrentManualFixture
    original_set = f.flow.async_set_unique_id

    async def concurrent_unique(value):
        await original_set(value)
        f.flow.entries.append(duplicate)

    if phase == "unique_id":
        f.flow.async_set_unique_id = concurrent_unique
    result = await f.flow.async_step_manual({"base_url": " http://manual-beta:8099/ ", "api_key": NEW_KEY})
    assert result == {"type": "abort", "reason": "already_configured"}
    assert stable == before and duplicate.data["api_key"] == KEY and not f.flow.updated
    assert len(f.state.health_calls) == int(phase != "before")


@pytest.mark.anyio
@pytest.mark.parametrize("step", ["reconfigure", "reauth_confirm", "advanced", "telegram"])
@pytest.mark.parametrize("managed", [False, True])
async def test_editing_never_switches_existing_origin(multi, step, managed):
    f = multi
    entry = make_entry(managed=managed)
    before = copy.deepcopy(entry)
    f.flow.entries = [entry]
    options = f.Options()
    options.config_entry = entry
    target = options if step in ("advanced", "telegram") else f.flow
    result = await getattr(target, "async_step_" + step)({"base_url": "http://another:8099", "api_key": NEW_KEY})
    if managed and target is f.flow:
        assert result == {"type": "abort", "reason": "different_installation"}
    else:
        assert result["errors"] == {"base": "different_installation"}
    assert not f.state.health_calls
    assert entry == before and not f.flow.updated


@pytest.mark.anyio
async def test_manual_same_normalized_origin_rotation_keeps_unique_id(multi):
    f = multi
    entry = make_entry(managed=False, legacy=False)
    entry.options.update(telegram_event_entity="", allowed_chats=[])
    f.flow.entries = [entry]
    before_id = entry.unique_id
    result = await f.flow.async_step_reconfigure({"base_url": entry.data["base_url"] + "/", "api_key": NEW_KEY})
    assert result["type"] == "abort" and entry.unique_id == before_id
    assert entry.data["api_key"] == entry.options["api_key"] == NEW_KEY


@pytest.mark.anyio
async def test_managed_slug_cannot_mask_a_different_stored_origin(multi):
    f = multi
    entry = make_entry(BETA, legacy=False)
    entry.data["base_url"] = "http://another:8099"
    f.flow.entries = [entry]
    f.state.records = [announcement(BETA)]
    before = copy.deepcopy(entry)
    result = await f.flow.async_step_user()
    assert result["reason"] == "invalid_discovery" and not f.state.health_calls
    assert entry == before


@pytest.mark.anyio
@pytest.mark.parametrize("version", ["1.1.0", "1.1.1b1", "1.1.1"])
async def test_safe_distinct_titles_derive_only_from_validated_slug_and_health(multi, version):
    f = multi
    f.state.version = version
    f.state.records = [announcement(BETA)]
    result = await f.flow.async_step_user()
    assert result["title"] == f"Menú y Compra{' Beta' if version == '1.1.1b1' else ''} ({BETA})"
    assert "http" not in result["title"] and KEY not in result["title"]


@pytest.mark.anyio
async def test_failed_beta_health_does_not_mutate_stable_or_create_entry(multi):
    f = multi
    stable = make_entry()
    f.flow.entries = [stable]
    before = copy.deepcopy(stable)
    f.state.records = [announcement(BETA)]
    f.state.health_error = api.AuthenticationError(KEY)
    result = await f.flow.async_step_user()
    assert result["errors"] == {"base": "invalid_auth"}
    assert stable == before and not f.flow.updated and not hasattr(f.flow, "unique_id")
    assert KEY not in repr(result)


@pytest.mark.anyio
async def test_manual_remains_available_when_supervisor_has_no_discovery(multi):
    f = multi
    f.flow.entries = [make_entry()]
    f.state.records = []
    result = await f.flow.async_step_user()
    assert result["menu_options"] == ["automatic", "manual"]


@pytest.mark.anyio
async def test_two_real_backend_origins_pair_refresh_and_auth_isolation_over_tcp(multi):
    """Real servers/SQLite/client; only canonical DNS and HA wrappers are fixtures."""
    f = multi
    async with real_backend() as stable_backend, real_backend() as beta_backend:
        ports = {
            STABLE.replace("_", "-"): int(stable_backend.url.rsplit(":", 1)[1]),
            BETA.replace("_", "-"): int(beta_backend.url.rsplit(":", 1)[1]),
        }

        class LoopbackOriginsDNSFixture(aiohttp.abc.AbstractResolver):
            async def resolve(self, host, port=0, family=socket.AF_INET):
                assert host in ports and port == 8099
                return [{"hostname": host, "host": "127.0.0.1", "port": ports[host],
                         "family": socket.AF_INET, "proto": 0, "flags": 0}]

            async def close(self):
                pass

        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(resolver=LoopbackOriginsDNSFixture())) as session:
            f.ns["BridgeClient"] = api.BridgeClient
            f.ns["async_get_clientsession"] = lambda hass: session
            f.state.records = [announcement(STABLE, key=stable_backend.token)]
            first = await f.flow.async_step_user()
            assert first["type"] == "create_entry"
            stable = install_created(f.flow, first)
            stable.unique_id = "menu_compra"  # Existing stable entry's legacy ID.
            stable.data.update(telegram_event_entity="event.existing", allowed_chats=[-100111])
            stable.options.update(telegram_event_entity="event.existing", allowed_chats=[-100222])
            before_stable = copy.deepcopy(stable)
            f.state.records.append(announcement(BETA, key=beta_backend.token))
            assert (await f.flow.async_step_user())["step_id"] == "select_app"
            second = await f.flow.async_step_select_app({"app_slug": BETA})
            assert second["type"] == "create_entry" and second["title"] == f"Menú y Compra ({BETA})"
            assert second["data"]["allowed_chats"] == [] and second["data"]["telegram_event_entity"] == ""
            beta = install_created(f.flow, second)
            assert stable == before_stable and len(f.flow.entries) == 2
            f.state.records = [announcement(BETA, key=stable_backend.token)]
            result = await f.flow.async_step_automatic()
            assert result["errors"] == {"base": "invalid_auth"}
            assert stable == before_stable and beta.data["api_key"] == beta_backend.token
            f.state.records = [announcement(BETA, key=beta_backend.token)]
            result = await f.flow.async_step_automatic()
            assert result["reason"] == "automatic_updated"
            assert stable == before_stable and beta.unique_id == "menu_compra:" + BETA
