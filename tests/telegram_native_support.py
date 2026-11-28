"""Isolated Core 2026.11.1 fixtures, not a running Home Assistant.

Only HA helper/service boundaries are fixtures. Production setup, unload, service
handlers, listener, router and aiohttp client execute unchanged against real TCP
FastAPI/SQLite. Never installs a homeassistant stub in sys.modules.

Helper signatures/lifecycle checked against the official Core 2026.11.1 sources:
https://github.com/home-assistant/core/blob/2026.11.1/homeassistant/helpers/event.py
https://github.com/home-assistant/core/blob/2026.11.1/homeassistant/config_entries.py
"""
from __future__ import annotations

import ast
import asyncio
from contextlib import asynccontextmanager
import copy
from datetime import date, datetime, timedelta, timezone
import inspect
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from test_ha_support import pure_module, real_backend

COMPONENT = Path(os.environ.get("MENU_COMPRA_TEST_COMPONENT_DIR", str(
    Path(__file__).resolve().parents[1] / "custom_components" / "menu_compra")))
DOMAIN = "menu_compra"
ENTITY = "event.telegram_native_fixture"
BOT = "telegram-existing-entry-2"
CHAT = -100987
THREAD = 45


class HAFixtureError(Exception):
    """Explicit HA service boundary error, not an installed HA exception."""


class ServiceValidationFixtureError(HAFixtureError):
    pass


class TelegramServiceSinkFixture:
    """The only delivery sink. Does NOT prove actual Telegram delivery."""
    def __init__(self):
        self.calls = []
        self.attempts = []
        self.fail_send = 0
        self.fail_ack = 0

    async def call(self, domain, service, data, **kwargs):
        assert domain == "telegram_bot", (domain, service)
        assert service in {"send_message", "answer_callback_query"}
        assert kwargs.get("blocking") is True
        payload = copy.deepcopy(data)
        self.attempts.append((service, payload))
        attr = "fail_send" if service == "send_message" else "fail_ack"
        if getattr(self, attr):
            setattr(self, attr, getattr(self, attr) - 1)
            raise HAFixtureError("fixture: Telegram delivery failed")
        self.calls.append((service, payload))

    @property
    def messages(self):
        return [data for service, data in self.calls if service == "send_message"]

    @property
    def acknowledgements(self):
        return [data for service, data in self.calls if service == "answer_callback_query"]

    def button(self, label):
        return next(data for row in self.messages[-1].get("inline_keyboard", [])
                    for text, data in row if label in text)


class ServiceRegistryFixture:
    """Real production registered handlers + real probatio schemas, HA dispatch fixture."""
    def __init__(self, sink):
        self.handlers = {}
        self.sink = sink

    def has_service(self, domain, name):
        return (domain, name) in self.handlers

    def async_register(self, domain, name, handler, *, schema, supports_response):
        assert supports_response == "optional"
        self.handlers[domain, name] = (handler, schema)

    def async_remove(self, domain, name):
        self.handlers.pop((domain, name), None)

    async def async_call(self, domain, service, data, **kwargs):
        if domain == "telegram_bot":
            return await self.sink.call(domain, service, data, **kwargs)
        handler, schema = self.handlers[domain, service]
        return await handler(SimpleNamespace(service=service, data=schema(copy.deepcopy(data))))


class EntryFixture:
    def __init__(self, hass, backend, options):
        self.hass = hass
        self.entry_id = "menu-native-entry"
        self.data = {"base_url": backend.url, "api_key": backend.token,
                     "telegram_event_entity": ENTITY, "allowed_chats": [CHAT]}
        self.options = copy.deepcopy(options)
        self.runtime_data = None
        self.unload_callbacks = []
        self.update_listeners = []

    def add_update_listener(self, callback):
        self.update_listeners.append(callback)
        return lambda: self.update_listeners.remove(callback)

    def async_on_unload(self, callback):
        self.unload_callbacks.append(callback)

    def async_create_background_task(self, hass, target, name, eager_start=True):
        assert hass is self.hass
        return hass.async_create_background_task(target, name, eager_start)

    def async_create_task(self, hass, target, name=None, eager_start=True):
        assert hass is self.hass
        return hass.async_create_task(target, name, eager_start)

    async def run_unload_callbacks(self):
        callbacks, self.unload_callbacks = self.unload_callbacks, []
        for callback in callbacks:
            result = callback()
            if inspect.isawaitable(result):
                await result


class HassFixture:
    def __init__(self, backend):
        self.backend = backend
        self.data = {}
        self.sink = TelegramServiceSinkFixture()
        self.services = ServiceRegistryFixture(self.sink)
        self.state_values = {}
        self.states = SimpleNamespace(get=self.state_values.get)
        self.registry = {ENTITY: SimpleNamespace(config_entry_id=BOT, platform="telegram_bot")}
        self.bot_entries = {BOT: SimpleNamespace(domain="telegram_bot", entry_id=BOT)}
        self.registrations = []
        self.created_tasks = []
        self.unsubscribe_calls = 0
        self.reloads = []
        self.config_entries = SimpleNamespace(async_get_entry=self.bot_entries.get, async_reload=self.reload)
        # There is deliberately no event bus, automation, Telegram token or bot receiver.

    async def reload(self, entry_id):
        self.reloads.append(entry_id)

    def async_create_background_task(self, target, name, eager_start=True):
        task = asyncio.create_task(target, name=name)
        self.created_tasks.append(task)
        return task

    def async_create_task(self, target, name=None, eager_start=True):
        return self.async_create_background_task(target, name or "fixture-task", eager_start)

    def track(self, hass, entities, action, job_type=None):
        assert hass is self
        entities = [entities] if isinstance(entities, str) else list(entities)
        assert entities and all(value.startswith("event.") for value in entities)
        registration = SimpleNamespace(entities=entities, action=action, active=True)
        self.registrations.append(registration)

        def unsubscribe():
            assert registration.active, "native unsubscribe must only be called once"
            registration.active = False
            self.unsubscribe_calls += 1
        return unsubscribe

    def emit(self, event):
        entity = event.data["entity_id"]
        new_state = event.data["new_state"]
        if new_state is None:
            self.state_values.pop(entity, None)
        else:
            self.state_values[entity] = new_state
        for registration in tuple(self.registrations):
            if registration.active and entity in registration.entities:
                result = registration.action(event)
                assert not inspect.isawaitable(result), "receive must enqueue synchronously, not spawn per event"


class LocalImports(ast.NodeTransformer):
    """Replace dependency imports only; preserve every production executable branch."""
    def visit_ImportFrom(self, node):
        if not node.level and not (node.module or "").startswith("homeassistant"):
            return node
        return [ast.copy_location(ast.Assign(
            targets=[ast.Name(id=alias.asname or alias.name, ctx=ast.Store())],
            value=ast.Call(func=ast.Name(id="_fixture_resolve", ctx=ast.Load()),
                           args=[ast.Constant(node.module), ast.Constant(alias.name), ast.Constant(node.level)],
                           keywords=[])), node) for alias in node.names]


def load_wrappers(hass):
    """Execute actual wrapper AST with local helper imports, no global HA stubs."""
    vol = pytest.importorskip("probatio", reason="Run pinned HA schemas with the provided Python 3.14")
    helper_modules = {
        "homeassistant.core": SimpleNamespace(callback=lambda func: func,
            SupportsResponse=SimpleNamespace(OPTIONAL="optional")),
        "homeassistant.exceptions": SimpleNamespace(HomeAssistantError=HAFixtureError,
            ServiceValidationError=ServiceValidationFixtureError,
            ConfigEntryAuthFailed=HAFixtureError, ConfigEntryNotReady=HAFixtureError),
        "homeassistant.helpers.aiohttp_client": SimpleNamespace(async_get_clientsession=lambda h: h.backend.session),
        "homeassistant.helpers.event": SimpleNamespace(async_track_state_change_event=hass.track),
        "homeassistant.util": SimpleNamespace(dt=SimpleNamespace(now=lambda: datetime.now(timezone.utc))),
        "homeassistant.helpers": SimpleNamespace(
            config_validation=SimpleNamespace(string=vol.Coerce(str), boolean=bool,
                date=lambda value: date.fromisoformat(str(value)), entity_id=vol.Coerce(str)),
            entity_registry=SimpleNamespace(async_get=lambda h: SimpleNamespace(async_get=h.registry.get))),
    }
    loaded = {}

    def resolve(module, name, level):
        if level:
            target = SimpleNamespace(**loaded[module]) if module in loaded else pure_module(module)
        else:
            assert module in helper_modules, f"Unpinned HA fixture import: {module}.{name}"
            target = helper_modules[module]
        return getattr(target, name)

    for filename, key in (("services.py", "services"), ("__init__.py", "integration")):
        path = COMPONENT / filename
        tree = LocalImports().visit(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        namespace = {"__name__": __name__, "_fixture_resolve": resolve}
        exec(compile(ast.fix_missing_locations(tree), str(path), "exec"), namespace)
        loaded[key] = namespace
    return SimpleNamespace(**loaded["integration"]), SimpleNamespace(**loaded["services"])


class NativeDriver:
    def __init__(self, backend, *, options=None):
        self.backend = backend
        self.hass = HassFixture(backend)
        self.entry = EntryFixture(self.hass, backend, options or {})
        self.integration, self.service_module = load_wrappers(self.hass)
        self.sequence = 0
        self.base = datetime.now(timezone.utc) - timedelta(seconds=5)

    @property
    def runtime(self):
        return self.entry.runtime_data

    @property
    def listener(self):
        cls = pure_module("telegram_listener").TelegramListener
        candidates = list(vars(self.runtime).values()) + [
            getattr(r.action, "__self__", None) for r in self.hass.registrations if r.active]
        return next((value for value in candidates if isinstance(value, cls)), None)

    @property
    def sink(self):
        return self.hass.sink

    async def setup(self):
        assert await self.integration.async_setup_entry(self.hass, self.entry) is True

    async def unload(self):
        assert await self.integration.async_unload_entry(self.hass, self.entry) is True
        await self.entry.run_unload_callbacks()
        await asyncio.sleep(0)

    def event(self, command="/comprar", args=("Pan",), *, callback=None, entity=ENTITY,
              chat=CHAT, actor=77, thread=THREAD, bot=BOT, event_type=None, old="auto", new="auto", msgid=None):
        self.sequence += 1
        stamp = self.base + timedelta(microseconds=self.sequence * 1000)
        previous = stamp - timedelta(microseconds=500)
        kind = event_type or ("telegram_callback" if callback is not None else "telegram_command")
        attrs = {"event_type": kind, "id": msgid if msgid is not None else self.sequence,
                 "chat_id": chat, "user_id": actor, "bot": {"config_entry_id": bot, "username": "mi_bot"},
                 # Real event entities include a datetime. Projection must not serialize the whole attrs.
                 "date": stamp}
        if callback is None:
            attrs.update(command=command, args=list(args), message_thread_id=thread)
        else:
            attrs.update(data=callback, message={"message_thread_id": thread, "date": stamp})
        old_state = SimpleNamespace(state=previous.isoformat(), attributes={}) if old == "auto" else (
            None if old is None else SimpleNamespace(state=old, attributes={}))
        new_state = SimpleNamespace(state=stamp.isoformat() if new == "auto" else new, attributes=attrs)
        return SimpleNamespace(data={"entity_id": entity, "old_state": old_state, "new_state": new_state})

    def emit(self, *args, **kwargs):
        event = self.event(*args, **kwargs)
        self.hass.emit(event)
        return event

    async def idle(self):
        assert self.listener is not None, "setup must automatically create and start TelegramListener"
        await asyncio.wait_for(self.listener.async_wait_idle(), 10)

    def legacy_data(self, event):
        return {"config_entry_id": self.entry.entry_id, "event_entity": event.data["entity_id"],
                "event_timestamp": event.data["new_state"].state,
                "previous_timestamp": event.data["old_state"].state,
                "event_data": pure_module("telegram").event_payload(event.data["new_state"].attributes)}

    async def legacy(self, event):
        return await self.hass.services.async_call(DOMAIN, "telegram_update", self.legacy_data(event),
                                                  blocking=True, return_response=True)


@asynccontextmanager
async def native_driver(*, options=None):
    original = {name: value for name, value in sys.modules.items()
                if name == "homeassistant" or name.startswith("homeassistant.")}
    async with real_backend() as backend:
        driver = NativeDriver(backend, options=options)
        try:
            await driver.setup()
            yield driver
        finally:
            if driver.entry.entry_id in driver.hass.data.get(DOMAIN, {}):
                await driver.unload()
            # Test failures must never leave a real TCP server or worker behind.
            for task in driver.hass.created_tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*driver.hass.created_tasks, return_exceptions=True)
    assert original == {name: value for name, value in sys.modules.items()
                        if name == "homeassistant" or name.startswith("homeassistant.")}
