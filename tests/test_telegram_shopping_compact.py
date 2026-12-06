"""QA independiente de compra compacta y /comprar por lotes.

Ejecuta TelegramRouter.handle y BridgeClient contra FastAPI/SQLite reales. Solo
la salida telegram_bot es un sink explícito; no instala stubs globales de HA.
No importa parsers nuevos ni inspecciona el almacén privado de tickets.
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
import json
import re

import pytest

from test_ha_support import anyio_backend as anyio_backend
from test_ha_support import api, pure_module, real_backend, ui
from telegram_native_support import BOT, CHAT, ENTITY, THREAD, TelegramServiceSinkFixture


tg = pure_module("telegram")
pytestmark = pytest.mark.anyio


class CompactDriver:
    def __init__(self, client, *, clock=None):
        self.sink = TelegramServiceSinkFixture()
        self.sequence = 0
        kwargs = {"clock": clock} if clock is not None else {}
        self.router = tg.TelegramRouter(client, ENTITY, {CHAT, 123}, self.send, **kwargs)

    async def send(self, update, payload):
        await self.sink.call("telegram_bot", "send_message", payload, blocking=True)

    def update(self, command="/compra", text="", *, callback=None, chat=CHAT,
               actor=77, thread=THREAD, entity=ENTITY, bot=BOT, msgid=None):
        self.sequence += 1
        attrs = {"id": self.sequence if msgid is None else msgid, "chat_id": chat,
                 "user_id": actor, "bot": {"username": "mi_bot", "config_entry_id": bot}}
        if callback is None:
            kind = "telegram_command"
            attrs.update(command=command, args=text.split(), message_thread_id=thread)
        else:
            kind = "telegram_callback"
            attrs.update(data=callback, message={"message_thread_id": thread})
        return tg.Update(entity, f"compact-{self.sequence}", kind, attrs, bot)

    async def command(self, command="/compra", text="", **kwargs):
        return await self.router.handle(self.update(command, text, **kwargs))

    async def click(self, nonce, **kwargs):
        return await self.router.handle(self.update(callback=nonce, **kwargs))

    def button(self, contains, *, messages=None):
        messages = self.sink.messages[-1:] if messages is None else messages
        matches = [nonce for message in messages
                   for row in message.get("inline_keyboard", []) for label, nonce in row
                   if contains.casefold() in label.casefold()]
        assert len(matches) == 1, (contains, matches, messages)
        return matches[0]


def rows(data):
    return [row for group in data["groups"] for row in group["items"]]


def quantities(data):
    return {row["product_name"].casefold(): float(row["quantity"]) for row in rows(data)}


def item_buttons(message):
    return [row for row in message.get("inline_keyboard", [])
            if any("quitar" in label.casefold() for label, _ in row)
            and any("marcar" in label.casefold() for label, _ in row)]


def utf16(text):
    return len(text.encode("utf-16-le")) // 2


def panel_metrics(messages, snapshot):
    """Métricas por bloque: filas visibles, parejas de acciones y límites reales."""
    return {
        "products": len(snapshot),
        "messages": len(messages),
        "blocks": [{"utf16": utf16(message["message"]),
                    "visible": sum(row["product_name"] in message["message"] for row in snapshot),
                    "item_button_rows": len(item_buttons(message)),
                    "buttons": sum(len(row) for row in message.get("inline_keyboard", []))}
                   for message in messages],
    }


def assert_compact_blocks(messages, snapshot):
    assert messages, "No se envió la lista"
    visible = []
    for message in messages:
        text = message["message"]
        assert message["parse_mode"] == "plain_text"
        assert message["config_entry_id"] == BOT
        assert message["chat_id"] == CHAT
        assert message["message_thread_id"] == THREAD
        assert utf16(text) <= 4000
        assert not re.search(r"página|\d+\s*/\s*\d+|\bcomprados\b", text, re.I)
        assert not any(0xD800 <= ord(char) <= 0xDFFF for char in text)
        local = [row for row in snapshot if row["product_name"] in text]
        local.sort(key=lambda row: text.index(row["product_name"]))
        visible.extend(row["id"] for row in local)
        buttons = item_buttons(message)
        assert len(buttons) == len(local), "Cada bloque debe llevar SOLO los botones de sus filas"
        assert sum(len(row) for row in message.get("inline_keyboard", [])) <= 100
        for record, actions in zip(local, buttons, strict=True):
            assert len(actions) == 2
            mark, remove = actions
            assert re.search(rf"^[☐☑] #{record['id']} · ", text, re.M)
            assert mark[0] == f"{'Desmarcar' if record['checked'] else 'Marcar'} #{record['id']}"
            assert remove[0] == "Quitar"
            for label, nonce in actions:
                assert not re.search(r"[+±−]\s*1|\bID\b", label, re.I)
                assert nonce.startswith("mc:") and len(nonce.encode("utf-8")) <= 64
        for keyboard_row in message.get("inline_keyboard", []):
            for label, _ in keyboard_row:
                assert not re.search(r"página|siguiente|anterior|más productos|[◀▶]|[+±−]\s*1", label, re.I)
    assert visible == [row["id"] for row in snapshot], "Lista entera, ordenada y sin duplicados/truncamiento"


async def product(backend, name, *, unit="ud", shop_id=1, category_id=1):
    return await ui(backend, "POST", "products", {
        "name": name, "category_id": category_id, "supermarket_id": shop_id,
        "price_cents": 125, "unit": unit,
    })


async def add(backend, name, quantity=1, **kwargs):
    record = await product(backend, name, **kwargs)
    await backend.client.quick_add(name, quantity, record["id"])
    return record


async def sparse_snapshot(backend):
    # Los IDs no coinciden con la posición visible, ni siquiera el tercero.
    await add(backend, "Descartable")
    dummy = rows(await backend.client.shopping())[0]
    for name in ("Zeta", "Bravo", "Eco", "Alfa", "Delta", "Charlie", "Hotel", "Golf"):
        await add(backend, name)
    await backend.client.remove_shopping(dummy["id"])
    snapshot = rows(await backend.client.shopping())
    assert snapshot[2]["id"] != 3 and snapshot[2]["product_id"] != 3
    assert [row["id"] for row in snapshot] != list(range(1, len(snapshot) + 1))
    return snapshot


async def observe_writes(backend, monkeypatch):
    writes = []
    original = backend.client._request

    async def request(method, path, **kwargs):
        if method != "GET":
            writes.append((method, path, kwargs.get("body")))
        return await original(method, path, **kwargs)

    monkeypatch.setattr(backend.client, "_request", request)
    return writes


async def test_entire_list_over_six_and_compact_quantity_units_checked():
    async with real_backend() as backend:
        specifications = [("Unidad simple", 1, "ud"), ("Unidad doble", 2, "ud"),
                          ("Pollo decimal", 1.4, "kg"), ("Arroz kilogramo", 1, "kg"),
                          ("Manzanas", 1, "ud"), ("Tomates", 1, "ud"),
                          ("Yogur", 1, "ud"), ("Zanahoria", 1, "ud")]
        for name, quantity, unit in specifications:
            await add(backend, name, quantity, unit=unit)
        snapshot = rows(await backend.client.shopping())
        single = next(row for row in snapshot if row["product_name"] == "Unidad simple")
        await backend.client.update_shopping(single["id"], checked=True)
        snapshot = rows(await backend.client.shopping())
        driver = CompactDriver(backend.client)
        assert await driver.command() is True
        assert_compact_blocks(driver.sink.messages, snapshot)
        assert len(driver.sink.messages) == 1
        text = driver.sink.messages[0]["message"]
        def line_for(name):
            return next(line for line in text.splitlines() if name in line)
        assert "☑" in line_for("Unidad simple")
        for name in ("Unidad simple", "Unidad doble"):
            assert not re.search(r"\bud\b", line_for(name), re.I)
        assert not re.search(r"\b1(?:[.,]0)?\s*(?:x|×|ud)\b", line_for("Unidad simple"), re.I)
        assert re.search(r"\b2\s*x", line_for("Unidad doble"), re.I)
        assert re.search(r"\b1,4\s*kg\s*x", line_for("Pollo decimal"), re.I)
        assert re.search(r"\b1\s*kg\s*x", line_for("Arroz kilogramo"), re.I)
        assert "1.4" not in text


@pytest.mark.parametrize("count,long_names", [(55, False), (30, True)], ids=["over-100-buttons", "over-4000-utf16"])
async def test_large_list_automatic_aligned_blocks_and_metrics(count, long_names):
    async with real_backend() as backend:
        for index in range(count):
            name = f"Producto {index:03d}" + (" 🍞🥑" * 35 if long_names else "")
            await add(backend, name)
        snapshot = rows(await backend.client.shopping())
        if long_names:
            assert sum(utf16(row["product_name"]) for row in snapshot) > 4000
        else:
            assert 2 * len(snapshot) > 100
        driver = CompactDriver(backend.client)
        await driver.command()
        metrics = panel_metrics(driver.sink.messages, snapshot)
        print("COMPACT_METRICS " + json.dumps(metrics, ensure_ascii=False, sort_keys=True))
        assert len(driver.sink.messages) > 1, metrics
        assert_compact_blocks(driver.sink.messages, snapshot)
        # Verificar también los callbacks de bloques anteriores, no solo el último.
        first_message = driver.sink.messages[0]
        first_visible = next(row for row in snapshot if row["product_name"] in first_message["message"])
        nonce = item_buttons(first_message)[0][0][1]
        await driver.click(nonce)
        current = rows(await backend.client.shopping())
        assert [row["id"] for row in current if row["checked"]] == [first_visible["id"]]


@pytest.mark.parametrize("mutation", ["none", "reorder", "delete-before", "insert-before", "delete-target"])
async def test_third_visible_button_is_bound_to_snapshot_identity(mutation):
    async with real_backend() as backend:
        snapshot = await sparse_snapshot(backend)
        target = snapshot[2]
        driver = CompactDriver(backend.client)
        await driver.command()
        messages = driver.sink.messages
        assert_compact_blocks(messages, snapshot)
        third = [actions for message in messages for actions in item_buttons(message)][2]
        mark = third[0][1]
        if mutation == "reorder":
            moving = snapshot[-1]
            existing = await backend.client.product(moving["product_id"])
            await ui(backend, "PUT", f"products/{existing['id']}", {
                "name": "Aaardvark", "category_id": existing["category_id"],
                "supermarket_id": existing["supermarket_id"], "price_cents": existing["price_cents"],
                "unit": existing["unit"],
            })
        elif mutation == "delete-before":
            await backend.client.remove_shopping(snapshot[0]["id"])
        elif mutation == "insert-before":
            await add(backend, "Aabacate nuevo")
        elif mutation == "delete-target":
            await backend.client.remove_shopping(target["id"])
        before = rows(await backend.client.shopping())
        if mutation in {"reorder", "delete-before", "insert-before"}:
            assert before[2]["id"] != target["id"]
        await driver.click(mark)
        after = rows(await backend.client.shopping())
        if mutation == "delete-target":
            assert after == before
            assert re.search(r"no|cambiad|misma|existe", driver.sink.messages[-1]["message"], re.I)
        else:
            assert [row["id"] for row in after if row["checked"]] == [target["id"]]
            assert {row["id"]: row["quantity"] for row in after} == {row["id"]: row["quantity"] for row in before}


async def test_mark_and_unmark_are_absolute_even_after_external_change_and_one_shot():
    async with real_backend() as backend:
        await add(backend, "Pan")
        row = rows(await backend.client.shopping())[0]
        driver = CompactDriver(backend.client)
        await driver.command()
        mark = item_buttons(driver.sink.messages[-1])[0][0][1]
        await backend.client.update_shopping(row["id"], checked=True)
        await driver.click(mark)
        assert rows(await backend.client.shopping())[0]["checked"] is True
        unmark = item_buttons(driver.sink.messages[-1])[0][0][1]
        assert "Desmarcar" in item_buttons(driver.sink.messages[-1])[0][0][0]
        await backend.client.update_shopping(row["id"], checked=False)
        await driver.click(unmark)
        assert rows(await backend.client.shopping())[0]["checked"] is False
        await backend.client.update_shopping(row["id"], checked=True)
        await driver.click(unmark)
        assert rows(await backend.client.shopping())[0]["checked"] is True
        assert "caduc" in driver.sink.messages[-1]["message"].casefold()


async def test_third_remove_requires_confirmation_and_preserves_catalogue_menu():
    async with real_backend() as backend:
        snapshot = await sparse_snapshot(backend)
        target = snapshot[2]
        await backend.client.add_menu("2026-11-16", "lunch", "Sopa intacta")
        catalogue = await backend.client.products()
        driver = CompactDriver(backend.client)
        await driver.command()
        third = [actions for message in driver.sink.messages for actions in item_buttons(message)][2]
        await driver.click(third[1][1])
        assert rows(await backend.client.shopping()) == snapshot
        assert target["product_name"] in driver.sink.messages[-1]["message"]
        confirmation = driver.button("confirmar")
        await backend.client.remove_shopping(snapshot[0]["id"])
        await add(backend, "Aabacate insertado")
        await driver.click(confirmation)
        current = rows(await backend.client.shopping())
        assert target["id"] not in {row["id"] for row in current}
        assert {row["id"] for row in snapshot[1:] if row["id"] != target["id"]} <= {row["id"] for row in current}
        assert (await backend.client.product(target["product_id"]))["name"] == target["product_name"]
        assert len(await backend.client.products()) == len(catalogue) + 1
        assert [entry["text"] for entry in (await backend.client.menu("2026-11-16"))["entries"]] == ["Sopa intacta"]
        before_replay = await backend.client.shopping()
        await driver.click(confirmation)
        assert await backend.client.shopping() == before_replay


@pytest.mark.parametrize("boundary", ["actor", "chat", "thread", "bot", "entity", "ttl"])
async def test_compact_remove_confirmation_retains_authorization_and_ttl(boundary):
    async with real_backend() as backend:
        await add(backend, "Pan")
        clock = [100.0]
        driver = CompactDriver(backend.client, clock=lambda: clock[0])
        await driver.command()
        await driver.click(item_buttons(driver.sink.messages[-1])[0][1][1])
        confirmation = driver.button("confirmar")
        kwargs = {"actor": {"actor": 88}, "chat": {"chat": 123}, "thread": {"thread": THREAD + 1},
                  "bot": {"bot": "other-bot"}, "entity": {"entity": "event.other"}, "ttl": {}}[boundary]
        if boundary == "ttl":
            clock[0] += driver.router.TTL + 1
        await driver.click(confirmation, **kwargs)
        assert len(rows(await backend.client.shopping())) == 1
        if boundary != "ttl":
            # Un intruso no consume el nonce de su dueño.
            await driver.click(confirmation)
            assert rows(await backend.client.shopping()) == []


async def test_remove_cancel_and_changed_identity_do_not_remove_replacement():
    async with real_backend() as backend:
        await add(backend, "Pan")
        replacement = await product(backend, "Producto diferente")
        driver = CompactDriver(backend.client)
        await driver.command()
        await driver.click(item_buttons(driver.sink.messages[-1])[0][1][1])
        await driver.click(driver.button("Cancelar"))
        assert len(rows(await backend.client.shopping())) == 1
        await driver.command()
        await driver.click(item_buttons(driver.sink.messages[-1])[0][1][1])
        confirmation = driver.button("confirmar")
        backup = await ui(backend, "GET", "backup")
        backup["tables"]["shopping_items"][0]["product_id"] = replacement["id"]
        await ui(backend, "POST", "restore", backup)
        before = await backend.client.shopping()
        await driver.click(confirmation)
        assert await backend.client.shopping() == before


@pytest.mark.parametrize("text,expected", [
    ("pan, helado de chocolate, pollo", {"pan": 1, "helado de chocolate": 1, "pollo": 1}),
    ("2 pan, 1,4 pollo", {"pan": 2, "pollo": 1.4}),
    ("  2   café   molido  ,   1,4   piña  ,  3  helado de chocolate  ",
     {"café molido": 2, "piña": 1.4, "helado de chocolate": 3}),
    ("0,001 azafrán, 100000 pan, 1.234 pollo", {"azafrán": 0.001, "pan": 100000, "pollo": 1.234}),
])
async def test_buy_segments_preserve_quantities_names_accents_and_deduplicate_updates(text, expected):
    async with real_backend() as backend:
        driver = CompactDriver(backend.client)
        update = driver.update("/comprar", text, msgid=900)
        await asyncio.gather(*(driver.router.handle(update) for _ in range(4)))
        await driver.router.handle(replace(update, timestamp="redelivery-other-timestamp"))
        assert quantities(await backend.client.shopping()) == expected
        products = await backend.client.products()
        assert {record["name"].casefold() for record in products} == set(expected)
        assert all(record["price_cents"] == 0 for record in products)


@pytest.mark.parametrize("text", [
    "", "  ", ",", ", pan", "pan,", "pan,,pollo", "pan, ,pollo",
    "pan, 0 pollo", "pan, -1 pollo", "pan, 100001 pollo", "pan, 1,0001 pollo",
    "pan, 0.0001 pollo", "pan, 2", "pan, " + "ñ" * 181,
], ids=["empty", "whitespace", "separator", "leading-empty", "trailing-empty", "middle-empty",
        "space-empty", "zero", "negative", "too-large", "decimal-comma-precision", "precision",
        "missing-name", "name-too-long"])
async def test_entire_batch_is_prevalidated_before_any_write(text, monkeypatch):
    async with real_backend() as backend:
        writes = await observe_writes(backend, monkeypatch)
        driver = CompactDriver(backend.client)
        assert await driver.command("/comprar", text) is True
        assert writes == [], "Un segmento posterior inválido no permite escribir los anteriores"
        assert rows(await backend.client.shopping()) == []
        assert await backend.client.products() == []
        assert driver.sink.messages
        assert re.search(r"no|uso|válid|cantidad|nombre|vacío|vacía", driver.sink.messages[-1]["message"], re.I)


async def test_buy_repeated_product_segments_do_not_create_duplicate_rows():
    async with real_backend() as backend:
        driver = CompactDriver(backend.client)
        update = driver.update("/comprar", "2 pan, 3 pan, 1,4 pollo", msgid=901)
        await driver.router.handle(update)
        await driver.router.handle(update)
        assert quantities(await backend.client.shopping()) == {"pan": 5, "pollo": 1.4}
        assert len(await backend.client.products()) == 2


async def ambiguous_catalogue(backend):
    shops = [await ui(backend, "POST", "supermarkets", {"name": name})
             for name in ("Marca primera", "Marca elegida")]
    return {(name, shop["name"]): await product(backend, name, shop_id=shop["id"])
            for name in ("Leche", "Pan") for shop in shops}


def find_choice(driver, name, shop, *, since=0):
    matches = [nonce for message in driver.sink.messages[since:]
               for keyboard_row in message.get("inline_keyboard", []) for label, nonce in keyboard_row
               if name.casefold() in label.casefold() and shop.casefold() in label.casefold()]
    assert matches, (name, shop, driver.sink.messages[since:])
    return matches[-1]


async def test_multiple_ambiguous_segments_keep_selection_quantity_and_pending_context():
    async with real_backend() as backend:
        catalogue = await ambiguous_catalogue(backend)
        driver = CompactDriver(backend.client)
        await driver.command("/comprar", "2 leche, 1,4 pan, 3 pollo")
        assert not {row["product_id"] for row in rows(await backend.client.shopping())} & {
            record["id"] for record in catalogue.values()}
        first_choice = find_choice(driver, "Leche", "Marca elegida")
        # Otra compra no puede sustituir el contexto pendiente del botón anterior.
        await driver.command("/comprar", "4 arroz")
        await driver.click("mc:choose:12345")
        assert "leche" not in quantities(await backend.client.shopping())
        await driver.click(first_choice)
        pan_choice = find_choice(driver, "Pan", "Marca elegida")
        await driver.click(pan_choice)
        current = rows(await backend.client.shopping())
        assert quantities(await backend.client.shopping()) == {"leche": 2, "pan": 1.4, "pollo": 3, "arroz": 4}
        assert {row["product_id"] for row in current if row["product_name"] in {"Leche", "Pan"}} == {
            catalogue[("Leche", "Marca elegida")]["id"], catalogue[("Pan", "Marca elegida")]["id"]}
        await driver.click(first_choice)
        await driver.click(pan_choice)
        assert rows(await backend.client.shopping()) == current


async def test_pending_choice_revalidates_product_identity_before_buying():
    async with real_backend() as backend:
        catalogue = await ambiguous_catalogue(backend)
        driver = CompactDriver(backend.client)
        await driver.command("/comprar", "2 leche, 1,4 pan")
        choice = find_choice(driver, "Leche", "Marca elegida")
        selected = catalogue[("Leche", "Marca elegida")]
        await ui(backend, "PUT", f"products/{selected['id']}", {
            "name": "Otro producto restaurado", "category_id": selected["category_id"],
            "supermarket_id": selected["supermarket_id"], "price_cents": selected["price_cents"], "unit": selected["unit"],
        })
        await driver.click(choice)
        assert selected["id"] not in {row["product_id"] for row in rows(await backend.client.shopping())}
        assert "otro producto restaurado" not in quantities(await backend.client.shopping())
        assert re.search(r"cambiad|repite|nuevo|misma", driver.sink.messages[-1]["message"], re.I)


@pytest.mark.parametrize("lose_response", [False, True], ids=["before-second-write", "after-second-commit"])
async def test_mid_batch_failure_reports_partial_and_unattempted_without_retry(lose_response, monkeypatch):
    async with real_backend() as backend:
        original = backend.client.quick_add
        attempts = []

        async def fail_second(name, quantity=1, product_id=None, **kwargs):
            attempts.append((name.casefold(), quantity, product_id))
            if len(attempts) == 2:
                if lose_response:
                    await original(name, quantity, product_id, **kwargs)
                raise api.BridgeError("Conexión perdida: comprueba el resultado; no se ha reintentado.")
            return await original(name, quantity, product_id, **kwargs)

        monkeypatch.setattr(backend.client, "quick_add", fail_second)
        driver = CompactDriver(backend.client)
        update = driver.update("/comprar", "2 pan, 1,4 pollo, 3 arroz", msgid=902)
        await driver.router.handle(update)
        assert [attempt[0] for attempt in attempts] == ["pan", "pollo"]
        actual = quantities(await backend.client.shopping())
        assert actual == ({"pan": 2, "pollo": 1.4} if lose_response else {"pan": 2})
        report = "\n".join(message["message"] for message in driver.sink.messages).casefold()
        assert "pan" in report and "pollo" in report and "arroz" in report
        assert re.search(r"parcial|añadid|completad|confirmad", report), report
        assert re.search(r"no (?:se (?:ha|han) )?intent|sin intentar|no procesad|pendiente", report), report
        assert not re.search(r"(?:no se ha añadido nada|todo (?:el lote )?(?:cancelado|revertido)|operación atómica)", report)
        assert re.search(r"no.{0,30}reintent|sin reintent|comprueba|revisa", report), report
        await driver.router.handle(update)
        await driver.router.handle(replace(update, timestamp="same-id-redelivered"))
        assert len(attempts) == 2
        assert quantities(await backend.client.shopping()) == actual
