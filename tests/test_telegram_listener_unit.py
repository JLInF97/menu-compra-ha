"""Listener puro con eventos/dispatch FIXTURE, no arranca Home Assistant.

El router real se usa en deduplicación; la escritura y el sink son fixtures
explícitas. Las pruebas del backend real permanecen en test_ha_telegram.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from test_ha_support import anyio_backend as anyio_backend, pure_module

listener_module = pure_module("telegram_listener")
tg = pure_module("telegram")
TelegramListener = listener_module.TelegramListener


class EventFixture:
    def __init__(self):
        self.base = datetime.now(timezone.utc) - timedelta(seconds=2)
        self.sequence = 0

    def event(self, **attrs):
        self.sequence += 1
        previous = self.base + timedelta(milliseconds=self.sequence * 10)
        current = previous + timedelta(milliseconds=1)
        payload = {"event_type": "telegram_command", "chat_id": -100, "user_id": 7,
                   "id": self.sequence, "command": "/comprar", "args": ["2", "Pan"],
                   "bot": {"config_entry_id": "fixture-bot", "username": "fixture_bot"},
                   "message": {"message_thread_id": 42}, "date": current}
        payload.update(attrs)
        return SimpleNamespace(data={"entity_id": "event.fixture",
            "old_state": SimpleNamespace(state=previous.isoformat(), attributes={}),
            "new_state": SimpleNamespace(state=current.isoformat(), attributes=payload)})


def router_fixture():
    return SimpleNamespace(event_entity="event.fixture", allowed_chats={-100})


@pytest.mark.anyio
async def test_receive_snapshots_projection_before_scheduling_and_never_replays_start():
    calls, unsubscribed = [], []

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    event = EventFixture().event()
    listener.receive(event)  # No procesa antes de la suscripción/start.
    listener.start(asyncio.create_task, lambda: unsubscribed.append(True))
    await asyncio.sleep(0)
    assert calls == []
    listener.receive(event)
    attrs = event.data["new_state"].attributes
    attrs["args"].append("CAMBIADO")
    attrs["bot"]["config_entry_id"] = "otro-bot"
    attrs["message"]["message_thread_id"] = 99
    await listener.async_wait_idle()
    assert len(calls) == 1
    snapshot = calls[0]
    assert set(snapshot) == {"event_entity", "event_timestamp", "previous_timestamp", "event_data"}
    assert snapshot["event_data"]["args"] == ["2", "Pan"]
    assert snapshot["event_data"]["bot"]["config_entry_id"] == "fixture-bot"
    assert snapshot["event_data"]["message"] == {"message_thread_id": 42}
    assert "date" not in snapshot["event_data"]
    await listener.async_stop()
    await listener.async_stop()
    listener.receive(EventFixture().event())
    assert len(calls) == 1 and unsubscribed == [True]
    assert listener.task.done()


@pytest.mark.anyio
async def test_serial_worker_recovers_after_failure_without_logging_contents(caplog):
    events, calls, active = EventFixture(), [], 0

    async def dispatch(data):
        nonlocal active
        active += 1
        assert active == 1
        try:
            calls.append(data["event_data"]["id"])
            await asyncio.sleep(0)
            if len(calls) == 1:
                raise RuntimeError("SECRET ChatID 12345 /comprar password")
        finally:
            active -= 1

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    for _ in range(3):
        listener.receive(events.event())
    await listener.async_wait_idle()
    assert calls == [1, 2, 3]
    assert "no se reintenta" in caplog.text
    assert "SECRET" not in caplog.text and "12345" not in caplog.text
    assert not any(record.exc_info for record in caplog.records)
    await listener.async_stop()


@pytest.mark.anyio
async def test_full_queue_discards_incoming_event_without_retry(caplog):
    events, calls = EventFixture(), []

    async def dispatch(data):
        calls.append(data["event_data"]["id"])

    listener = TelegramListener(router_fixture(), dispatch, max_pending=2)
    listener.start(asyncio.create_task, lambda: None)
    first, second, overflow = [events.event() for _ in range(3)]
    for event in (first, second, overflow):
        listener.receive(event)
    await listener.async_wait_idle()
    listener.receive(overflow)
    await listener.async_wait_idle()
    assert calls == [1, 2]
    assert "Cola Telegram llena" in caplog.text
    await listener.async_stop()


@pytest.mark.anyio
async def test_stop_cancels_active_dispatch_discards_queue_and_unsubscribes_once():
    events, calls, unsubscribed = EventFixture(), [], []
    entered, cancelled = asyncio.Event(), asyncio.Event()

    async def dispatch(data):
        calls.append(data["event_data"]["id"])
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: unsubscribed.append(True))
    listener.receive(events.event())
    await entered.wait()
    listener.receive(events.event())
    listener.stop()
    listener.stop()
    listener.receive(events.event())
    await listener.async_stop()
    await asyncio.wait_for(listener.async_wait_idle(), 1)
    assert cancelled.is_set() and calls == [1] and unsubscribed == [True]
    assert listener.task.done()


@pytest.mark.anyio
async def test_direct_entry_task_cancellation_also_discards_queue_and_unsubscribes():
    unsubscribed = []

    async def dispatch(data):
        pass

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: unsubscribed.append(True))
    await asyncio.sleep(0)
    listener.task.cancel()
    await asyncio.gather(listener.task, return_exceptions=True)
    assert unsubscribed == [True]
    await listener.async_stop()
    await asyncio.wait_for(listener.async_wait_idle(), 1)
    assert unsubscribed == [True] and listener.task.done()


@pytest.mark.anyio
async def test_filters_allowlist_commands_bot_suffix_and_callback_prefix():
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    invalid = [{"chat_id": 99}, {"chat_id": True}, {"user_id": 0}, {"user_id": True},
               {"event_type": "telegram_text"}, {"command": "/start"},
               {"command": "/comprar@otro_bot"}, {"event_type": "telegram_callback", "data": "other:nonce"},
               {"event_type": "telegram_callback", "data": None}, {"restored": True}]
    for attrs in invalid:
        listener.receive(events.event(**attrs))
    foreign = events.event()
    foreign.data["entity_id"] = "event.other"
    listener.receive(foreign)
    for attrs in ({"command": "/COMPRA@FIXTURE_BOT"}, {"event_type": "telegram_callback", "data": "mc:nonce"}):
        listener.receive(events.event(**attrs))
    await listener.async_wait_idle()
    assert len(calls) == 2
    await listener.async_stop()


@pytest.mark.anyio
async def test_timestamp_awareness_increasing_age_and_missing_previous_are_conservative():
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    for old in (None, "unknown", "unavailable", "not-a-date"):
        event = events.event()
        event.data["old_state"] = None if old is None else SimpleNamespace(state=old)
        listener.receive(event)
    for old, new in (
        (datetime.now(), datetime.now()),  # Naive, nunca asumir zona horaria.
        (events.base, events.base),
        (events.base, events.base - timedelta(seconds=1)),
        (events.base - timedelta(seconds=200), events.base - timedelta(seconds=180)),
        (events.base, datetime.now(timezone.utc) + timedelta(seconds=30)),
    ):
        event = events.event()
        event.data["old_state"].state, event.data["new_state"].state = old.isoformat(), new.isoformat()
        listener.receive(event)
    event = events.event()
    listener.receive(event)
    listener.receive(event)
    backward = events.event()
    backward.data["old_state"].state = (events.base - timedelta(seconds=1)).isoformat()
    backward.data["new_state"].state = events.base.isoformat()
    listener.receive(backward)
    await listener.async_wait_idle()
    assert len(calls) == 1
    await listener.async_stop()


@pytest.mark.anyio
async def test_native_dispatch_and_legacy_router_share_dedup_and_lock():
    """Cliente/sink fixtures: verifica router real, no entrega Telegram/HA."""
    writes, replies = [], []

    async def quick_add(*args):
        writes.append(args)
        await asyncio.sleep(0)

    async def send(update, payload):
        replies.append(payload)

    router = tg.TelegramRouter(SimpleNamespace(quick_add=quick_add), "event.fixture", {-100}, send)

    async def dispatch(data):
        return await router.handle(tg.Update(data["event_entity"], data["event_timestamp"],
            data["event_data"]["event_type"], data["event_data"], "fixture-bot"))

    listener = TelegramListener(router, dispatch)
    listener.start(asyncio.create_task, lambda: None)
    event = EventFixture().event()
    listener.receive(event)
    update = tg.Update("event.fixture", event.data["new_state"].state, "telegram_command",
                       tg.event_payload(event.data["new_state"].attributes), "fixture-bot")
    await asyncio.gather(*(router.handle(update) for _ in range(5)), listener.async_wait_idle())
    assert len(writes) == 1 and len(replies) == 1
    await listener.async_stop()


@pytest.mark.anyio
@pytest.mark.parametrize("old_state", ["unknown", "unavailable"])
async def test_first_native_command_uses_real_aware_previous_state_last_updated(old_state):
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    event = events.event(command="/menuc", args=[])
    # Una zona distinta de UTC verifica que no se inventa ni normaliza el valor.
    updated = events.base.astimezone(timezone(timedelta(hours=2)))
    event.data["old_state"] = SimpleNamespace(state=old_state, last_updated=updated)
    listener.receive(event)
    await listener.async_wait_idle()
    assert len(calls) == 1
    assert calls[0]["previous_timestamp"] == updated.isoformat()
    assert calls[0]["event_timestamp"] == event.data["new_state"].state
    assert calls[0]["event_data"]["command"] == "/menuc"
    await listener.async_stop()


@pytest.mark.anyio
@pytest.mark.parametrize("old_state", ["unknown", "unavailable"])
@pytest.mark.parametrize("invalid_updated", [None, "iso-string", "naive", "missing"])
async def test_first_native_command_rejects_absent_non_datetime_or_naive_last_updated(old_state, invalid_updated):
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    event = events.event()
    previous = SimpleNamespace(state=old_state)
    if invalid_updated != "missing":
        previous.last_updated = (datetime.now() if invalid_updated == "naive" else
                                 events.base.isoformat() if invalid_updated == "iso-string" else None)
    event.data["old_state"] = previous
    listener.receive(event)
    await listener.async_wait_idle()
    assert calls == []
    await listener.async_stop()


@pytest.mark.anyio
@pytest.mark.parametrize("old_state", ["unknown", "unavailable"])
@pytest.mark.parametrize("invalid_new", ["equal", "before", "stale", "naive", "future"])
async def test_first_native_command_rejects_restore_nonincreasing_stale_or_naive_new_timestamp(old_state, invalid_new):
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    event = events.event()
    updated = events.base
    timestamp = {
        "equal": updated,
        "before": updated - timedelta(seconds=1),
        "stale": updated - timedelta(seconds=180),
        "naive": datetime.now(),
        "future": datetime.now(timezone.utc) + timedelta(seconds=30),
    }[invalid_new]
    if invalid_new == "stale":
        updated = timestamp - timedelta(seconds=1)
    event.data["old_state"] = SimpleNamespace(state=old_state, last_updated=updated)
    event.data["new_state"].state = timestamp.isoformat()
    listener.receive(event)
    await listener.async_wait_idle()
    assert calls == []
    await listener.async_stop()


@pytest.mark.anyio
async def test_first_command_fallback_is_not_used_for_missing_state_or_other_invalid_values():
    calls, events = [], EventFixture()

    async def dispatch(data):
        calls.append(data)

    listener = TelegramListener(router_fixture(), dispatch)
    listener.start(asyncio.create_task, lambda: None)
    for previous in (None, SimpleNamespace(state="invalid", last_updated=events.base)):
        event = events.event()
        event.data["old_state"] = previous
        listener.receive(event)
    await listener.async_wait_idle()
    assert calls == []
    await listener.async_stop()


@pytest.mark.parametrize("size", [True, 0, -1, 1.5])
def test_queue_must_have_a_positive_integer_limit(size):
    with pytest.raises(ValueError):
        TelegramListener(router_fixture(), None, max_pending=size)
