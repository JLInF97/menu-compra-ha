"""Probe Core2026.11.1 REAL; bot/salud/salida/resolver son fixtures explícitas.

Ejecutar en la imagen oficial fijada en CI, sin red exterior ni credenciales.
No arranca Telegram Bot ni simula una entrega Telegram en Internet. La suite
pytest separada prueba las operaciones contra la app FastAPI/SQLite real.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import MappingProxyType


async def run(component_dir: Path) -> dict:
    # Imports reales: no sys.modules['homeassistant'] ni adaptadores de helpers.
    from aiohttp import web
    from aiohttp.resolver import ThreadedResolver
    from homeassistant import loader
    from homeassistant.bootstrap import async_load_base_functionality
    from homeassistant.components.network import async_get_network
    from homeassistant.config_entries import ConfigEntries, ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers import entity_registry as er
    from homeassistant.helpers.aiohttp_client import DATA_RESOLVER, async_get_clientsession

    assert importlib.metadata.version('homeassistant') == '2026.11.1'
    spec = importlib.util.spec_from_file_location('_menu_compra_real_core_probe', component_dir / '__init__.py',
                                               submodule_search_locations=[str(component_dir)])
    component = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = component
    spec.loader.exec_module(component)
    from _menu_compra_real_core_probe.telegram import event_payload

    key = 'explicit-probe-fixture-' + 'x' * 43
    stable_key = 'explicit-stable-probe-fixture-' + 'y' * 43
    checks = []
    sends = []
    server = web.Application()
    # Datos HTTP explícitamente fixture: Core y sus helpers sí son reales.
    fixture_rows = [
        {'id': 42, 'product_id': 1042, 'product_name': 'Platano', 'quantity': 1, 'unit': 'ud', 'checked': False, 'supermarket_name': 'Marca'},
        {'id': 7, 'product_id': 1007, 'product_name': 'Cebollas', 'quantity': 2, 'unit': 'ud', 'checked': False, 'supermarket_name': 'Marca'},
        {'id': 93, 'product_id': 1093, 'product_name': 'Pollo', 'quantity': 1.4, 'unit': 'kg', 'checked': False, 'supermarket_name': 'Marca'},
        *[{'id': 100 + n, 'product_id': 1100 + n, 'product_name': f'Producto fixture {n}', 'quantity': 1,
           'unit': 'ud', 'checked': False, 'supermarket_name': 'Marca'} for n in range(4, 9)],
    ]
    fixture_patches, fixture_buys = [], []

    def origin(request):
        is_stable = request.transport.get_extra_info('sockname')[1] == stable_port
        assert request.headers.get('Authorization') == 'Bearer ' + (stable_key if is_stable else key)
        return 'stable' if is_stable else 'beta'

    async def health(request):
        return web.json_response({'status': 'ok', 'version': '1.1.1' if origin(request) == 'stable' else '1.1.2b2'})

    async def shopping(request):
        # Frontera HTTP explícita, no se presenta como backend/SQLite real.
        source = origin(request)
        rows = fixture_rows if source == 'beta' else []
        return web.json_response({'probe_origin_fixture': source,
                                  'groups': [{'items': rows}] if rows else [], 'count': len(rows),
                                  'checked_count': sum(row['checked'] for row in rows)})

    async def patch_shopping(request):
        assert origin(request) == 'beta'
        item_id, fields = int(request.match_info['item_id']), await request.json()
        assert fields == {'checked': True}
        row = next(item for item in fixture_rows if item['id'] == item_id)
        fixture_patches.append((item_id, fields))
        row.update(fields)
        return web.json_response(row)

    async def quick_add(request):
        assert origin(request) == 'beta'
        data = await request.json()
        fixture_buys.append((data['name'], data['quantity']))
        return web.json_response({'status': 'added', 'name': data['name'], 'quantity': data['quantity']})

    server.router.add_get('/bridge/v1/health', health)
    server.router.add_get('/bridge/v1/shopping', shopping)
    server.router.add_patch('/bridge/v1/shopping/items/{item_id}', patch_shopping)
    server.router.add_post('/bridge/v1/shopping/quick-add', quick_add)
    runner = web.AppRunner(server, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, '127.0.0.1', 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    stable_site = web.TCPSite(runner, '127.0.0.1', 0)
    await stable_site.start()
    stable_sockets = getattr(stable_site._server, 'sockets', None)
    assert stable_sockets
    stable_port = stable_sockets[0].getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='mc-real-core-probe-') as directory:
        hass = HomeAssistant(directory)
        hass.config_entries = ConfigEntries(hass, {})
        session = None
        resolver_fixture = ThreadedResolver()
        try:
            # Mismo bootstrap base que Core: prepara también device/area/etc.
            # EntityRegistry depende del registro de dispositivos desde 2026.11.
            loader.async_setup(hass)
            await loader.async_get_custom_components(hass)
            assert await async_load_base_functionality(hass)
            # El resolver aiohttp real requiere el singleton de red de Core.
            # Solo detecta adaptadores locales; Docker sigue con --network none.
            await async_get_network(hass)
            # Fixture explícita de la frontera DNS. La URL usa 127.0.0.1:
            # no se resuelve ningún nombre ni se arranca mDNS en --network none.
            # Conservamos el helper/sesión/conector de HA reales, sin monkeypatch.
            hass.data[DATA_RESOLVER] = resolver_fixture
            session = async_get_clientsession(hass)
            registry = er.async_get(hass)
            def make_entry(domain, data, unique_id):
                return ConfigEntry(version=1, minor_version=1, domain=domain,
                                   title='Explicit CI probe fixture', data=data, options={},
                                   source='user', unique_id=unique_id, discovery_keys=MappingProxyType({}),
                                   subentries_data=None)

            bot = make_entry('telegram_bot', {}, 'explicit-bot-fixture')
            entry = make_entry('menu_compra', {'base_url': f'http://127.0.0.1:{port}', 'api_key': key,
                                              'telegram_event_entity': 'event.explicit_probe_bot',
                                              'allowed_chats': [77]}, 'menu_compra')
            # Registros reales de Core. No cargar el receptor Telegram: no hay token.
            hass.config_entries._entries[bot.entry_id] = bot
            hass.config_entries._entries[entry.entry_id] = entry
            record = registry.async_get_or_create('event', 'telegram_bot', 'explicit-probe-event',
                                                  suggested_object_id='explicit_probe_bot', config_entry=bot)
            assert record.entity_id == 'event.explicit_probe_bot'
            entity = record.entity_id

            async def capture(call):
                sends.append(dict(call.data))

            hass.services.async_register('telegram_bot', 'send_message', capture)
            hass.services.async_register('telegram_bot', 'answer_callback_query', capture)
            now = datetime.now(timezone.utc)

            def stamp():
                nonlocal now
                now = max(datetime.now(timezone.utc), now + timedelta(milliseconds=1))
                return now.isoformat()

            def attrs(message_id, chat=77):
                return {'event_type': 'telegram_command', 'id': message_id, 'chat_id': chat,
                        'user_id': 77, 'command': '/menuc', 'args': [],
                        'bot': {'config_entry_id': bot.entry_id, 'username': 'explicit_probe_bot'}}

            hass.states.async_set(entity, 'unknown', {'event_type': None})
            assert await component.async_setup_entry(hass, entry)
            runtime = entry.runtime_data
            listener = runtime.listener
            assert listener is not None
            await hass.async_block_till_done()
            await asyncio.wait_for(listener.async_wait_idle(), timeout=10)
            assert not sends, 'No debe reproducir el estado anterior al setup'
            checks.append('setup-registers-native-listener-without-automation-or-replay')

            before = hass.states.get(entity).last_updated.isoformat()
            timestamp = stamp()
            event_attrs = attrs(1)
            hass.states.async_set(entity, timestamp, event_attrs)
            await hass.async_block_till_done()
            await asyncio.wait_for(listener.async_wait_idle(), timeout=10)
            assert len(sends) == 1
            assert sends[0]['config_entry_id'] == bot.entry_id and sends[0]['chat_id'] == 77
            assert sends[0]['parse_mode'] == 'plain_text' and 'Menú y Compra' in sends[0]['message']
            checks.append('first-fresh-command-from-unknown-state-and-real-core-roundtrip')

            # Servicio compatible real y mismo router: no produce otra respuesta.
            await hass.services.async_call('menu_compra', 'telegram_update', {
                'config_entry_id': entry.entry_id, 'event_entity': entity,
                'event_timestamp': timestamp, 'previous_timestamp': before,
                'event_data': event_payload(event_attrs)}, blocking=True, return_response=True)
            assert len(sends) == 1
            checks.append('legacy-and-native-share-deduplication')

            hass.states.async_set(entity, stamp(), attrs(2, chat=78))
            hass.states.async_set('event.unrelated_probe', stamp(), attrs(3))
            await hass.async_block_till_done()
            await asyncio.wait_for(listener.async_wait_idle(), timeout=10)
            assert len(sends) == 1
            checks.append('unauthorized-chat-and-unrelated-entity-have-no-effects')

            assert await component.async_unload_entry(hass, entry)
            await entry._async_process_on_unload(hass)
            assert listener.task is None or listener.task.done()
            assert not hass.services.has_service('menu_compra', 'telegram_update')
            hass.states.async_set(entity, stamp(), attrs(4))
            await hass.async_block_till_done()
            assert len(sends) == 1
            checks.append('unload-removes-listener-task-and-services')

            assert await component.async_setup_entry(hass, entry)
            await hass.async_block_till_done()
            listener = entry.runtime_data.listener
            await asyncio.wait_for(listener.async_wait_idle(), timeout=10)
            assert len(sends) == 1
            hass.states.async_set(entity, stamp(), attrs(5))
            await hass.async_block_till_done()
            await asyncio.wait_for(listener.async_wait_idle(), timeout=10)
            assert len(sends) == 2
            checks.append('reload-has-one-listener-and-does-not-replay-current-state')
            assert await component.async_unload_entry(hass, entry)
            await entry._async_process_on_unload(hass)

            # Opciones actualizadas con la API real después de cerrar el listener.
            hass.config_entries.async_update_entry(entry, options={'telegram_event_entity': '', 'allowed_chats': []})
            assert await component.async_setup_entry(hass, entry)
            assert entry.runtime_data.listener is None
            hass.states.async_set(entity, stamp(), attrs(6))
            await hass.async_block_till_done()
            assert len(sends) == 2
            checks.append('cleared-options-disable-native-telegram')
            assert await component.async_unload_entry(hass, entry)
            await entry._async_process_on_unload(hass)

            # Dos orígenes, credenciales y chats distintos con helpers Core reales.
            stable_entry = make_entry('menu_compra', {
                'base_url': f'http://127.0.0.1:{stable_port}', 'api_key': stable_key,
                'telegram_event_entity': entity, 'allowed_chats': [78]}, 'menu_compra:stable-probe-fixture')
            hass.config_entries._entries[stable_entry.entry_id] = stable_entry
            hass.config_entries.async_update_entry(entry, options={'telegram_event_entity': entity, 'allowed_chats': [77]})
            assert await component.async_setup_entry(hass, entry)
            assert await component.async_setup_entry(hass, stable_entry)
            for target, expected in ((entry, 'beta'), (stable_entry, 'stable')):
                result = await hass.services.async_call('menu_compra', 'get_shopping', {
                    'config_entry_id': target.entry_id}, blocking=True, return_response=True)
                assert result['probe_origin_fixture'] == expected
            before_sends = len(sends)
            hass.states.async_set(entity, stamp(), attrs(7, chat=77))
            hass.states.async_set(entity, stamp(), attrs(8, chat=78))
            await hass.async_block_till_done()
            for target in (entry, stable_entry):
                await asyncio.wait_for(target.runtime_data.listener.async_wait_idle(), timeout=10)
            assert len(sends) == before_sends + 2
            assert sorted(send['chat_id'] for send in sends[before_sends:]) == [77, 78]
            checks.append('multiple-origins-credentials-services-and-telegram-chats-remain-scoped')

            # Nuevos comandos atraviesan la entidad, listener y cliente HTTP reales.
            before_sends = len(sends)
            shopping_command = attrs(9)
            shopping_command.update(command='/compra', args=[])
            hass.states.async_set(entity, stamp(), shopping_command)
            await hass.async_block_till_done()
            for target in (entry, stable_entry):
                await asyncio.wait_for(target.runtime_data.listener.async_wait_idle(), timeout=10)
            panel = next(message for message in sends[before_sends:] if f"☐ #{fixture_rows[0]['id']} · Platano · Marca" in message.get('message', ''))
            assert f"☐ #{fixture_rows[1]['id']} · 2x Cebollas · Marca" in panel['message']
            assert f"☐ #{fixture_rows[2]['id']} · 1,4kg x Pollo · Marca" in panel['message']
            assert 'Producto fixture 8' in panel['message']
            assert 'página' not in panel['message'] and 'comprados' not in panel['message']
            assert [button[0] for button in panel['inline_keyboard'][2]] == ['Marcar #93', 'Quitar']
            checks.append('native-shopping-renders-all-rows-with-compact-quantities-without-pagination')

            callback_attrs = {'event_type': 'telegram_callback', 'id': 'explicit-compact-third-row',
                              'chat_id': 77, 'user_id': 77, 'data': panel['inline_keyboard'][2][0][1],
                              'bot': {'config_entry_id': bot.entry_id, 'username': 'explicit_probe_bot'}}
            hass.states.async_set(entity, stamp(), callback_attrs)
            await hass.async_block_till_done()
            for target in (entry, stable_entry):
                await asyncio.wait_for(target.runtime_data.listener.async_wait_idle(), timeout=10)
            assert fixture_patches == [(93, {'checked': True})]
            assert [row['checked'] for row in fixture_rows] == [False, False, True, False, False, False, False, False]
            checks.append('native-third-row-button-targets-snapshot-id-not-visible-position-as-id')

            buy_command = attrs(11)
            buy_command.update(command='/comprar', args=['pan,', 'helado', 'de', 'chocolate,', 'pollo'])
            hass.states.async_set(entity, stamp(), buy_command)
            await hass.async_block_till_done()
            for target in (entry, stable_entry):
                await asyncio.wait_for(target.runtime_data.listener.async_wait_idle(), timeout=10)
            assert fixture_buys == [('pan', 1), ('helado de chocolate', 1), ('pollo', 1)]
            checks.append('native-comma-buy-command-dispatches-each-product-once-to-correct-origin')

            beta_listener = entry.runtime_data.listener
            assert beta_listener is not None
            assert await component.async_unload_entry(hass, entry)
            await entry._async_process_on_unload(hass)
            assert beta_listener.task is None or beta_listener.task.done()
            assert hass.services.has_service('menu_compra', 'get_shopping')
            assert stable_entry.entry_id in hass.data['menu_compra']
            before_sends = len(sends)
            hass.states.async_set(entity, stamp(), attrs(13, chat=77))
            hass.states.async_set(entity, stamp(), attrs(14, chat=78))
            await hass.async_block_till_done()
            await asyncio.wait_for(stable_entry.runtime_data.listener.async_wait_idle(), timeout=10)
            assert len(sends) == before_sends + 1 and sends[-1]['chat_id'] == 78
            assert await component.async_unload_entry(hass, stable_entry)
            await stable_entry._async_process_on_unload(hass)
            assert not hass.services.has_service('menu_compra', 'get_shopping')
            checks.append('unloading-beta-keeps-stable-runtime-listener-and-services-alive')
        finally:
            # La sesión compartida la cierra Core mediante su evento CLOSE.
            # Llamar a session.close() viola su guard de propiedad en 2026.11.1.
            try:
                await hass.async_stop(force=True)
            finally:
                await resolver_fixture.close()
                await runner.cleanup()
        assert session is None or session.closed
    return {'success': True, 'core_version': '2026.11.1', 'real_core_helpers_and_registries': True,
            'real_telegram_delivery': False, 'real_user_home_assistant': False,
            'bot_config_entry_fixture': True, 'http_health_fixture': True,
            'http_shopping_and_writes_fixture': True,
            'loopback_dns_resolver_fixture': True,
            'outgoing_service_sink_fixture': True, 'checks': checks, 'check_count': len(checks)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component-dir', type=Path, default=Path(__file__).resolve().parents[1] / 'custom_components/menu_compra')
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.component_dir.resolve())), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
