"""Menú y Compra: acciones locales y eventos Telegram, sin polling propio."""
from __future__ import annotations
from dataclasses import dataclass

from .api import AuthenticationError, BridgeClient, BridgeError
from .settings import DOMAIN
from .telegram import TelegramRouter
from .telegram_listener import TelegramListener


@dataclass
class Runtime:
    client: BridgeClient
    router: TelegramRouter
    listener: TelegramListener | None = None


async def async_setup_entry(hass, entry):
    from homeassistant.core import callback
    from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    from homeassistant.helpers.event import async_track_state_change_event
    from homeassistant.util import dt as dt_util
    from .services import async_register, telegram_update

    settings = {**entry.data, **entry.options}
    client = BridgeClient(async_get_clientsession(hass), settings["base_url"], settings["api_key"])
    try:
        await client.health()
    except AuthenticationError as err:
        raise ConfigEntryAuthFailed(str(err)) from None
    except BridgeError as err:
        raise ConfigEntryNotReady(str(err)) from None

    async def send(update, payload):
        # Destino explícito derivado del registro, nunca el primer bot del sistema.
        await hass.services.async_call("telegram_bot", "send_message", payload, blocking=True)

    router = TelegramRouter(client, settings.get("telegram_event_entity", ""),
                            set(settings.get("allowed_chats", [])), send,
                            today=lambda: dt_util.now().date())
    runtime = Runtime(client, router)
    entry.runtime_data = runtime
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = runtime
    if router.event_entity and router.allowed_chats:
        async def dispatch(data):
            # El mismo servicio valida registro, bot, snapshot y antigüedad.
            # La misma instancia router comparte lock/dedup con automatizaciones.
            return await telegram_update(hass, runtime, data)

        listener = runtime.listener = TelegramListener(router, dispatch)

        @callback
        def receive(event):
            listener.receive(event)

        unsubscribe = async_track_state_change_event(hass, router.event_entity, receive)
        listener.start(
            lambda coro: entry.async_create_background_task(hass, coro, "menu_compra telegram listener"),
            unsubscribe,
        )
        entry.async_on_unload(listener.stop)
    entry.async_on_unload(entry.add_update_listener(_options_updated))
    async_register(hass)
    return True


async def _options_updated(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    from .services import SERVICE_NAMES
    loaded = hass.data.get(DOMAIN, {})
    runtime = loaded.get(entry.entry_id)
    if runtime is not None and runtime.listener is not None:
        # Cerrar la recepción antes de retirar runtime/servicios y esperar
        # cualquier cancelación: nunca dejar un trabajador de una carga anterior.
        runtime.listener.stop()
        await runtime.listener.async_stop()
    loaded.pop(entry.entry_id, None)
    if not loaded:
        for service in SERVICE_NAMES:
            hass.services.async_remove(DOMAIN, service)
    return True
