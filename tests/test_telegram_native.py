"""Independent native Telegram QA: no automation and no global HA stubs.

REAL: production listener/router/client and FastAPI/SQLite over loopback TCP.
FIXTURE: Core 2026.11.1 helpers, config entries, event/state dispatch and Telegram
service delivery. These tests are NOT a running Core or actual Telegram delivery.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import copy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from test_ha_support import anyio_backend as anyio_backend, pure_module
from telegram_native_support import (
    BOT, CHAT, DOMAIN, ENTITY, THREAD, EntryFixture,
    ServiceValidationFixtureError, native_driver,
)

pytestmark = pytest.mark.anyio


def rows(data):
    return pure_module("telegram").shopping_rows(data)


def explicit_destinations(driver):
    assert driver.sink.messages
    for payload in driver.sink.messages:
        assert payload["config_entry_id"] == BOT
        assert payload["chat_id"] == CHAT
        assert payload["message_thread_id"] == THREAD
        assert payload["parse_mode"] == "plain_text"


async def test_setup_without_any_automation_receives_buy_and_preserves_legacy_services():
    async with native_driver() as d:
        assert len(d.hass.registrations) == 1
        assert d.hass.registrations[0].entities == [ENTITY]
        assert d.listener is not None and d.listener.task is not None
        assert not d.listener.task.done()
        assert len(d.hass.created_tasks) == 1
        assert d.hass.services.has_service(DOMAIN, "telegram_update")
        d.emit("/comprar@mi_bot", ["2,5", "Pan", "de", "pueblo"])
        await d.idle()
        data = rows(await d.backend.client.shopping())
        assert len(data) == 1
        assert data[0]["product_name"] == "Pan de pueblo"
        assert float(data[0]["quantity"]) == 2.5
        assert len(d.sink.messages) == 1 and "Añadido" in d.sink.messages[0]["message"]
        explicit_destinations(d)
        result = await d.hass.services.async_call(DOMAIN, "get_shopping", {
            "config_entry_id": d.entry.entry_id}, blocking=True, return_response=True)
        assert result["count"] == 1
        assert len(d.hass.created_tasks) == 1


async def test_native_compra_menu_callbacks_and_forum_keep_explicit_existing_bot():
    async with native_driver() as d:
        d.emit("/comprar", ["Pan"])
        await d.idle()
        d.emit("/compra")
        await d.idle()
        assert "Pan" in d.sink.messages[-1]["message"]
        mark = d.sink.button("Marcar")
        click = d.emit(callback=mark, msgid="native-query-001")
        await d.idle()
        assert rows(await d.backend.client.shopping())[0]["checked"] is True
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 1
        assert d.sink.acknowledgements == [{"config_entry_id": BOT, "callback_query_id": "native-query-001"}]
        # Native + old service still share the same consumed ticket/dedup cache.
        await d.legacy(click)
        assert rows(await d.backend.client.shopping())[0]["checked"] is True
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 1
        d.emit("/plato", ["2026-11-16", "comida", "Sopa", "nativa"])
        await d.idle()
        d.emit("/menu", ["2026-11-16"])
        await d.idle()
        assert "Sopa nativa" in d.sink.messages[-1]["message"]
        d.emit(callback=d.sink.button("Semana siguiente"), msgid="native-query-002")
        await d.idle()
        assert "23/11/26" in d.sink.messages[-1]["message"]
        explicit_destinations(d)
        assert all(payload["config_entry_id"] == BOT for payload in d.sink.acknowledgements)


@pytest.mark.parametrize("native_first", [True, False])
async def test_native_and_legacy_concurrent_share_one_runtime_lock_and_seen_ids(native_first):
    async with native_driver() as d:
        event = d.event("/comprar", ["3", "Único"], msgid=720)
        if native_first:
            d.hass.emit(event)
            legacy = asyncio.create_task(d.legacy(event))
        else:
            d.hass.state_values[ENTITY] = event.data["new_state"]
            legacy = asyncio.create_task(d.legacy(event))
            await asyncio.sleep(0)
            d.hass.emit(event)
        await asyncio.gather(legacy, d.idle())
        data = rows(await d.backend.client.shopping())
        assert len(data) == 1 and float(data[0]["quantity"]) == 3
        assert len(d.sink.messages) == 1
        assert d.hass.data[DOMAIN][d.entry.entry_id] is d.runtime
        assert d.runtime.router.client is d.runtime.client
        # Same Telegram message with a different HA timestamp is also a duplicate.
        d.emit("/comprar", ["3", "Único"], msgid=720)
        await d.idle()
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 3
        assert len(d.sink.messages) == 1


@pytest.mark.parametrize("bad", [
    {"chat": 999}, {"chat": float(CHAT)}, {"chat": True},
    {"actor": None}, {"actor": True}, {"actor": 0}, {"entity": "event.other"},
    {"command": "/otro"}, {"command": "/comprar@another_bot"},
    {"callback": "other_feature:nonce"}, {"event_type": "telegram_text"},
    {"bot": "untrusted-attributes-bot"},
    {"old": None}, {"old": "unknown"}, {"old": "unavailable"},
    {"new": "unknown"}, {"new": "unavailable"}, {"new": "not-a-timestamp"},
    {"old": "not-a-timestamp"},
])
async def test_unauthorized_unrelated_and_restored_events_have_no_effect(bad):
    async with native_driver() as d:
        d.emit(**bad)
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert not d.listener.task.done(), "bad input must not kill the worker"
        d.emit("/comprar", ["Autorizado"])
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 1


@pytest.mark.parametrize("kind", ["removed", "restored"])
async def test_removed_or_explicitly_restored_state_has_no_effect(kind):
    async with native_driver() as d:
        event = d.event()
        if kind == "removed":
            event.data["new_state"] = None
        else:
            event.data["new_state"].attributes["restored"] = True
        d.hass.emit(event)
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert not d.listener.task.done()


@pytest.mark.parametrize("prior", ["unknown", "unavailable"])
async def test_first_fresh_native_command_uses_real_state_last_updated_after_unknown(prior):
    """Core State.last_updated is an aware datetime, not an event attrs claim.

    This new native recovery is intentionally NOT granted to the legacy service
    or blueprint: their previous_timestamp remains an explicit timestamp string.
    """
    async with native_driver() as d:
        event = d.event("/comprar", ["Primero sin repetir"], old=prior)
        stamp = datetime.fromisoformat(event.data["new_state"].state)
        event.data["old_state"].last_updated = stamp - timedelta(seconds=1)
        d.hass.emit(event)
        assert await d.legacy(event) == {"handled": False}
        await d.idle()
        actual = rows(await d.backend.client.shopping())
        assert len(actual) == 1 and actual[0]["product_name"] == "Primero sin repetir"
        assert float(actual[0]["quantity"]) == 1
        assert len(d.sink.messages) == 1
        explicit_destinations(d)


@pytest.mark.parametrize("case", ["restore_after_unavailable", "restore_after_unknown",
                                 "naive_last_updated", "missing_last_updated", "initial_none"])
async def test_unknown_recovery_rejects_restored_or_unverifiable_previous_state(case):
    async with native_driver() as d:
        prior = "unknown" if case == "restore_after_unknown" else "unavailable"
        event = d.event(old=None if case == "initial_none" else prior)
        stamp = datetime.fromisoformat(event.data["new_state"].state)
        if case.startswith("restore_after"):
            # The event timestamp predates the actual transition to unavailable:
            # this is restored data, not a new command received since that State.
            event.data["old_state"].last_updated = stamp + timedelta(seconds=1)
        elif case == "naive_last_updated":
            event.data["old_state"].last_updated = (stamp - timedelta(seconds=1)).replace(tzinfo=None)
        d.hass.emit(event)
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert not d.listener.task.done()


async def test_options_override_data_entity_and_chats_without_a_second_subscription():
    entity, chat = "event.options_bot", -100222
    async with native_driver(options={"telegram_event_entity": entity, "allowed_chats": [chat]}) as d:
        assert d.runtime.router.event_entity == entity
        assert d.runtime.router.allowed_chats == {chat}
        assert len(d.hass.registrations) == 1
        assert d.hass.registrations[0].entities == [entity]
        d.hass.registry[entity] = SimpleNamespace(config_entry_id=BOT, platform="telegram_bot")
        d.emit(args=["Wrong entity"])
        d.emit(entity=entity, args=["Wrong chat"])
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        d.emit(entity=entity, chat=chat, args=["Options selected"])
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 1
        assert d.sink.messages[-1]["chat_id"] == chat
        assert d.sink.messages[-1]["config_entry_id"] == BOT
        assert d.entry.data["telegram_event_entity"] == ENTITY
        assert d.entry.data["allowed_chats"] == [CHAT]


async def test_unloading_native_entry_keeps_legacy_services_for_another_loaded_entry():
    async with native_driver() as d:
        other = EntryFixture(d.hass, d.backend, {"telegram_event_entity": "", "allowed_chats": []})
        other.entry_id = "another-menu-entry"
        assert await d.integration.async_setup_entry(d.hass, other)
        try:
            d.emit(args=["Before unload"])
            await d.idle()
            await d.unload()
            assert d.hass.services.has_service(DOMAIN, "telegram_update")
            assert d.hass.services.has_service(DOMAIN, "get_shopping")
            result = await d.hass.services.async_call(DOMAIN, "get_shopping", {
                "config_entry_id": other.entry_id}, blocking=True, return_response=True)
            assert result["count"] == 1
            d.emit(args=["After unload"])
            await asyncio.sleep(0)
            assert (await d.backend.client.shopping())["count"] == 1
        finally:
            assert await d.integration.async_unload_entry(d.hass, other)
            await other.run_unload_callbacks()
        assert not d.hass.services.has_service(DOMAIN, "telegram_update")


@pytest.mark.parametrize("change", ["same", "backwards", "old", "future", "naive_new", "naive_old"])
async def test_timestamp_guards_have_no_writes_or_responses(change):
    async with native_driver() as d:
        now = datetime.now(timezone.utc)
        old, new = now - timedelta(seconds=1), now
        if change == "same":
            old = new
        elif change == "backwards":
            old = now + timedelta(seconds=1)
        elif change == "old":
            new = now - timedelta(seconds=121)
            old = new - timedelta(seconds=1)
        elif change == "future":
            new = now + timedelta(seconds=30)
        elif change == "naive_new":
            new = new.replace(tzinfo=None)
        else:
            old = old.replace(tzinfo=None)
        event = d.emit(old=old.isoformat(), new=new.isoformat())
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert not d.listener.task.done()
        # Both paths execute the same timestamp validation, not a native-only filter.
        assert await d.legacy(event) == {"handled": False}


@pytest.mark.parametrize("registry_case", ["missing", "wrong_platform", "missing_bot", "wrong_domain"])
async def test_bot_authority_comes_from_entity_registry_not_event_attrs(registry_case):
    async with native_driver() as d:
        if registry_case == "missing":
            d.hass.registry.clear()
        elif registry_case == "wrong_platform":
            d.hass.registry[ENTITY].platform = "other_integration"
        elif registry_case == "missing_bot":
            d.hass.bot_entries.clear()
        else:
            d.hass.bot_entries[BOT].domain = "other_integration"
        event = d.emit()
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert not d.listener.task.done()
        with pytest.raises(ServiceValidationFixtureError):
            await d.legacy(event)


@asynccontextmanager
async def controlled_listener(driver, *, max_pending=64):
    """Synchronize dispatch, but execute the actual shared service and backend."""
    await driver.listener.async_stop()
    listener_class = pure_module("telegram_listener").TelegramListener
    gate, started = asyncio.Event(), asyncio.Event()
    snapshots, tasks, unsubscribes = [], [], []

    async def dispatch(data):
        started.set()
        await gate.wait()
        snapshots.append(copy.deepcopy(data))
        return await driver.service_module.telegram_update(driver.hass, driver.runtime, data)

    def create_task(coro):
        task = asyncio.create_task(coro)
        tasks.append(task)
        return task

    listener = listener_class(driver.runtime.router, dispatch, max_pending=max_pending)
    listener.start(create_task, lambda: unsubscribes.append(True))
    try:
        yield SimpleNamespace(listener=listener, gate=gate, started=started, snapshots=snapshots,
                              tasks=tasks, unsubscribes=unsubscribes)
    finally:
        gate.set()
        await listener.async_stop()
        assert all(task.done() for task in tasks)
        assert unsubscribes == [True]


async def test_burst_preserves_argument_bot_and_forum_snapshots_in_order():
    async with native_driver() as d:
        async with controlled_listener(d) as c:
            events = []
            for number in range(16):
                event = d.event("/comprar@mi_bot", [str(number + 1), f"Ráfaga {number:02d}"])
                events.append(event)
                d.hass.state_values[ENTITY] = event.data["new_state"]
                c.listener.receive(event)
            await asyncio.wait_for(c.started.wait(), 2)
            for event in events:
                event.data["new_state"].attributes["args"][:] = ["999", "MUTATED"]
                event.data["new_state"].attributes["bot"]["username"] = "MUTATED"
                event.data["new_state"].attributes["message_thread_id"] = 999
            # A later HA state must not overwrite any already enqueued snapshot.
            d.hass.state_values[ENTITY] = SimpleNamespace(state=datetime.now(timezone.utc).isoformat(), attributes={})
            c.gate.set()
            await asyncio.wait_for(c.listener.async_wait_idle(), 10)
            assert len(c.snapshots) == 16
            assert [data["event_data"]["args"] for data in c.snapshots] == [
                [str(n + 1), f"Ráfaga {n:02d}"] for n in range(16)]
            assert [data["event_timestamp"] for data in c.snapshots] == [
                event.data["new_state"].state for event in events]
            assert [payload["message"] for payload in d.sink.messages] == [
                f"Añadido: {n + 1} × Ráfaga {n:02d}. Consulta /compra." for n in range(16)]
            actual = {row["product_name"]: float(row["quantity"]) for row in rows(await d.backend.client.shopping())}
            assert actual == {f"Ráfaga {n:02d}": float(n + 1) for n in range(16)}
            assert len(c.tasks) == 1
            explicit_destinations(d)


async def test_hundreds_of_events_use_one_worker_and_bounded_pending_queue():
    async with native_driver() as d:
        async with controlled_listener(d, max_pending=4) as c:
            first = d.event(args=["Flood 000"])
            d.hass.state_values[ENTITY] = first.data["new_state"]
            c.listener.receive(first)
            await asyncio.wait_for(c.started.wait(), 2)
            baseline_tasks = set(asyncio.all_tasks())
            for n in range(1, 301):
                event = d.event(args=[f"Flood {n:03d}"])
                d.hass.state_values[ENTITY] = event.data["new_state"]
                c.listener.receive(event)
            assert len(c.tasks) == 1 and c.listener.task is c.tasks[0]
            assert set(asyncio.all_tasks()) == baseline_tasks, "receive must not create hidden per-event tasks"
            c.gate.set()
            await asyncio.wait_for(c.listener.async_wait_idle(), 10)
            assert 1 <= len(c.snapshots) <= 5, "4 pending plus at most one dispatch in flight"
            names = [data["event_data"]["args"][0] for data in c.snapshots]
            assert names == sorted(names) and len(names) == len(set(names))
            actual = rows(await d.backend.client.shopping())
            assert {row["product_name"] for row in actual} == set(names)
            assert len(d.sink.messages) == len(names)
            assert not c.listener.task.done()


async def test_send_failure_does_not_repeat_committed_mutation_and_worker_continues():
    async with native_driver() as d:
        d.sink.fail_send = 1
        event = d.emit(args=["2", "Entrega perdida"], msgid=811)
        await d.idle()
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 2
        assert d.sink.messages == []
        assert len(d.sink.attempts) == 1
        await d.legacy(event)
        d.emit(args=["2", "Entrega perdida"], msgid=811)
        await d.idle()
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 2
        assert len(d.sink.attempts) == 1
        d.emit(args=["Después del error"])
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 2
        assert len(d.sink.messages) == 1 and not d.listener.task.done()


async def test_failed_callback_ack_does_not_replay_mutation_or_stop_next_command():
    async with native_driver() as d:
        d.emit(args=["Pan"])
        await d.idle()
        d.emit("/compra")
        await d.idle()
        mark = d.sink.button("Marcar")
        d.sink.fail_ack = 1
        event = d.emit(callback=mark, msgid="lost-ack")
        await d.idle()
        await d.legacy(event)
        assert rows(await d.backend.client.shopping())[0]["checked"] is True
        assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 1
        d.emit("/menu", [])
        await d.idle()
        assert "Semana del" in d.sink.messages[-1]["message"]
        assert not d.listener.task.done()


@asynccontextmanager
async def lose_first_write_response(backend, *, lose_write_number=1):
    """Real TCP forwarding proxy: backend commits; socket closes before response.

    Does not mock a backend response or method. Every request is forwarded to the
    real FastAPI app and SQLite; only the network response is intentionally lost.
    """
    requests, tasks = [], set()

    async def peer(reader, writer):
        task = asyncio.current_task()
        tasks.add(task)
        try:
            header = await reader.readuntil(b"\r\n\r\n")
            lines = header.decode("latin1").split("\r\n")
            method, path, _ = lines[0].split(" ", 2)
            headers = dict(line.split(": ", 1) for line in lines[1:] if ": " in line)
            size = next((int(value) for key, value in headers.items() if key.lower() == "content-length"), 0)
            body = await reader.readexactly(size)
            headers = {key: value for key, value in headers.items()
                       if key.lower() not in {"host", "connection", "content-length"}}
            requests.append((method, path))
            async with backend.session.request(method, backend.url + path, headers=headers,
                                               data=body, allow_redirects=False) as response:
                raw = await response.read()
                assert response.status < 400, raw
                if method == "POST" and path == "/bridge/v1/shopping/quick-add" and sum(
                    m == "POST" for m, _ in requests) == lose_write_number:
                    return  # Real commit, deliberately no HTTP status/body delivered.
                writer.write(f"HTTP/1.1 {response.status} OK\r\nContent-Type: application/json\r\nContent-Length: {len(raw)}\r\nConnection: close\r\n\r\n".encode() + raw)
                await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()
            tasks.discard(task)

    server = await asyncio.start_server(peer, "127.0.0.1", 0)
    try:
        yield SimpleNamespace(url=f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}", requests=requests)
    finally:
        server.close()
        await server.wait_closed()
        if tasks:
            await asyncio.gather(*tasks)


async def test_real_tcp_response_loss_never_retries_committed_write_and_worker_continues():
    async with native_driver() as d:
        async with lose_first_write_response(d.backend) as proxy:
            d.runtime.client.base_url = proxy.url
            event = d.emit(args=["4", "Red perdida"], msgid=901)
            await d.idle()
            assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 4
            assert "no se ha reintentado" in d.sink.messages[-1]["message"]
            await d.legacy(event)
            d.emit(args=["4", "Red perdida"], msgid=901)
            await d.idle()
            assert sum(method == "POST" for method, _ in proxy.requests) == 1
            assert float(rows(await d.backend.client.shopping())[0]["quantity"]) == 4
            d.emit(args=["Recuperado"])
            await d.idle()
            assert (await d.backend.client.shopping())["count"] == 2
            assert sum(method == "POST" for method, _ in proxy.requests) == 2
            assert not d.listener.task.done()


async def test_batch_real_tcp_middle_response_lost_reports_partial_and_unattempted_no_replay():
    async with native_driver() as d:
        async with lose_first_write_response(d.backend, lose_write_number=2) as proxy:
            d.runtime.client.base_url = proxy.url
            event = d.emit(args=["2", "Primero,", "1,4", "Interrumpido,", "No", "intentado"], msgid=902)
            await d.idle()
            actual = {row["product_name"]: float(row["quantity"]) for row in rows(await d.backend.client.shopping())}
            assert actual == {"Primero": 2, "Interrumpido": 1.4}
            message = d.sink.messages[-1]["message"]
            assert "Añadidos confirmados: 2 × Primero" in message
            assert "Interrumpido: 1,4 × Interrumpido" in message
            assert "No intentados: 1 × No intentado" in message
            assert "Comprueba el resultado en /compra" in message
            assert "No repitas el lote entero" in message
            await d.legacy(event)
            d.emit(args=["2", "Primero,", "1,4", "Interrumpido,", "No", "intentado"], msgid=902)
            await d.idle()
            assert sum(method == "POST" for method, _ in proxy.requests) == 2
            assert {row["product_name"]: float(row["quantity"]) for row in rows(await d.backend.client.shopping())} == actual
            assert not d.listener.task.done()


@pytest.mark.parametrize("options", [
    {"telegram_event_entity": ""}, {"allowed_chats": []},
    {"telegram_event_entity": "", "allowed_chats": []},
])
async def test_explicitly_cleared_options_disable_native_receiver_but_keep_services(options):
    async with native_driver(options=options) as d:
        assert d.hass.registrations == []
        assert d.hass.created_tasks == []
        assert d.hass.services.has_service(DOMAIN, "telegram_update")
        d.emit()
        await asyncio.sleep(0)
        assert (await d.backend.client.shopping())["count"] == 0
        assert d.sink.attempts == []
        assert d.entry.options == options
        result = await d.hass.services.async_call(DOMAIN, "get_shopping", {
            "config_entry_id": d.entry.entry_id}, blocking=True, return_response=True)
        assert result["count"] == 0


async def test_unload_reload_options_disable_remove_listener_worker_and_do_not_replay_current_state():
    async with native_driver() as d:
        d.emit(args=["Antes"])
        await d.idle()
        listener = d.listener
        assert len(d.entry.update_listeners) == 1
        await d.entry.update_listeners[0](d.hass, d.entry)
        assert d.hass.reloads == [d.entry.entry_id]
        await d.unload()
        assert listener.task is None or listener.task.done()
        assert not any(reg.active for reg in d.hass.registrations)
        assert d.hass.unsubscribe_calls == 1
        assert d.entry.update_listeners == []
        assert d.entry.entry_id not in d.hass.data.get(DOMAIN, {})
        assert not d.hass.services.has_service(DOMAIN, "telegram_update")
        # Sync/async stop must remain idempotent after HA unload callbacks.
        listener.stop()
        await listener.async_stop()
        d.emit(args=["Mientras descargado"])
        await asyncio.sleep(0)
        assert (await d.backend.client.shopping())["count"] == 1
        await d.setup()
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 1, "setup must not replay the current event state"
        assert sum(reg.active for reg in d.hass.registrations) == 1
        assert len(d.hass.created_tasks) == 2
        d.emit(args=["Después"])
        await d.idle()
        assert (await d.backend.client.shopping())["count"] == 2
        second = d.listener
        await d.unload()
        d.entry.options = {"telegram_event_entity": "", "allowed_chats": []}
        await d.setup()
        d.emit(args=["Deshabilitado"])
        await asyncio.sleep(0)
        assert second.task is None or second.task.done()
        assert not any(reg.active for reg in d.hass.registrations)
        assert len(d.hass.created_tasks) == 2
        assert d.hass.services.has_service(DOMAIN, "telegram_update")
        assert (await d.backend.client.shopping())["count"] == 2
        assert len(d.sink.messages) == 2


async def test_stop_discards_pending_snapshots_and_never_runs_after_stop():
    async with native_driver() as d:
        async with controlled_listener(d) as c:
            for n in range(5):
                event = d.event(args=[f"Never {n}"])
                d.hass.state_values[ENTITY] = event.data["new_state"]
                c.listener.receive(event)
            await asyncio.wait_for(c.started.wait(), 2)
            c.listener.stop()
            c.listener.stop()
            await c.listener.async_stop()
            c.gate.set()
            await asyncio.wait_for(c.listener.async_wait_idle(), 2)
            c.listener.receive(d.event(args=["After stop"]))
            await asyncio.sleep(0)
            assert c.snapshots == []
            assert (await d.backend.client.shopping())["count"] == 0
            assert d.sink.attempts == []
            assert c.unsubscribes == [True]
