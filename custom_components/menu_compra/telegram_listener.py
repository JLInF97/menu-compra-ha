"""Recepción Telegram serial, acotada y sin dependencias de Home Assistant.

Solo recibe transiciones nuevas, nunca lee/reproduce el estado al arrancar.
Tras unknown/unavailable usa exclusivamente el last_updated consciente de zona
del State anterior: permite el primer comando real sin reproducir restaurados.
Sin State anterior o sin ese timestamp fiable, el evento se ignora.
La fábrica de tareas y la suscripción pertenecen al ciclo de vida de HA.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from copy import deepcopy
from datetime import datetime, timezone
import logging
from typing import Any

from .telegram import COMMANDS, TelegramRouter, event_payload

_LOGGER = logging.getLogger(__name__)


class TelegramListener:
    """Snapshot inmediato y un único trabajador; nunca reintenta un update."""

    def __init__(self, router: TelegramRouter, dispatch: Callable[[dict], Awaitable[Any]], *, max_pending: int = 64):
        if type(max_pending) is not int or max_pending < 1:
            raise ValueError("max_pending debe ser un entero positivo")
        self.router = router
        self._dispatch = dispatch
        self._queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=max_pending)
        self._unsubscribe: Callable[[], None] | None = None
        self._stopped = False
        self._last_timestamp: datetime | None = None
        self.task: asyncio.Task | None = None

    def start(self, create_task: Callable[[Coroutine], asyncio.Task], unsubscribe: Callable[[], None]) -> None:
        """Arranca una vez con una tarea gestionada por la entrada HA."""
        if self._stopped:
            unsubscribe()
            raise RuntimeError("El listener Telegram ya está cerrado")
        if self.task is not None:
            # No duplicar el trabajador ni filtrar una segunda suscripción.
            if unsubscribe is not self._unsubscribe:
                unsubscribe()
            return
        self._unsubscribe = unsubscribe
        worker = self._run()
        try:
            self.task = create_task(worker)
        except BaseException:
            worker.close()
            self.stop()
            raise

    def receive(self, event) -> None:
        """Callback síncrono: filtra y copia antes de ceder el control a HA."""
        if self._stopped or self.task is None or self.task.done():
            return
        try:
            data = event.data
            if data.get("entity_id") != self.router.event_entity or not self.router.allowed_chats:
                return
            old, new = data.get("old_state"), data.get("new_state")
            if old is None or new is None:
                return
            previous_timestamp = old.state
            if previous_timestamp in ("unknown", "unavailable"):
                previous = getattr(old, "last_updated", None)
                if not isinstance(previous, datetime) or previous.utcoffset() is None:
                    return
                previous_timestamp = previous.isoformat()
            else:
                previous = datetime.fromisoformat(previous_timestamp)
            timestamp = datetime.fromisoformat(new.state)
            if previous.utcoffset() is None or timestamp.utcoffset() is None:
                return
            age = (datetime.now(timezone.utc) - timestamp).total_seconds()
            if (timestamp <= previous or age < -5 or age > 120
                    or (self._last_timestamp is not None and timestamp <= self._last_timestamp)):
                return
            if new.attributes.get("restored"):
                return
            attrs = event_payload(dict(new.attributes))
            chat, actor = attrs.get("chat_id"), attrs.get("user_id")
            if (type(chat) is not int or chat == 0 or chat not in self.router.allowed_chats
                    or type(actor) is not int or actor <= 0):
                return
            if attrs.get("event_type") == "telegram_command":
                command = attrs.get("command")
                if not isinstance(command, str):
                    return
                base, _, suffix = command.partition("@")
                bot = attrs.get("bot")
                if not isinstance(bot, Mapping):
                    return
                if base.lower() not in COMMANDS or (suffix and suffix.lower() != str(bot.get("username", "")).lower()):
                    return
            elif attrs.get("event_type") == "telegram_callback":
                if not isinstance(attrs.get("data"), str) or not attrs["data"].startswith("mc:"):
                    return
            else:
                return
            # event_payload excluye date y mensajes anidados; deepcopy también
            # separa args del State original antes de que pueda ser mutado.
            snapshot = {"event_entity": data["entity_id"], "event_timestamp": new.state,
                        "previous_timestamp": previous_timestamp, "event_data": deepcopy(attrs)}
            self._last_timestamp = timestamp
            self._queue.put_nowait(snapshot)
        except asyncio.QueueFull:
            # Descartar el entrante: nunca repetir una escritura incierta.
            _LOGGER.warning("Cola Telegram llena; evento descartado sin reintento")
        except Exception:
            # No incluir excepciones, atributos, IDs, contenido ni secretos.
            _LOGGER.debug("Evento Telegram no válido; descartado")

    async def _run(self) -> None:
        try:
            while not self._stopped:
                snapshot = await self._queue.get()
                try:
                    await self._dispatch(snapshot)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    _LOGGER.warning("No se ha podido procesar un evento Telegram; no se reintenta")
                finally:
                    self._queue.task_done()
        finally:
            # También limpiar si Core cancela directamente la tarea de entrada.
            self.stop()

    def stop(self) -> None:
        """Desuscribe, cierra la recepción y cancela/descarta sin esperar I/O."""
        if self._stopped:
            return
        self._stopped = True
        unsubscribe, self._unsubscribe = self._unsubscribe, None
        if unsubscribe is not None:
            try:
                unsubscribe()
            except Exception:
                _LOGGER.warning("No se ha podido cerrar la suscripción Telegram")
        while not self._queue.empty():
            self._queue.get_nowait()
            self._queue.task_done()
        if self.task is not None and not self.task.done():
            self.task.cancel()

    async def async_stop(self) -> None:
        """Espera el fin de la tarea para que unload no deje efectos pendientes."""
        self.stop()
        if self.task is not None:
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def async_wait_idle(self) -> None:
        """Espera solo los eventos ya recibidos; útil para pruebas locales."""
        await self._queue.join()
