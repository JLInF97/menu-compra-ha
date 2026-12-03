"""Marca es solo una etiqueta: API, SQLite y copias v3 conservan supermarket*.

Todos los datos son sintéticos y se guardan en la base temporal del fixture del
proyecto. No se cargan ni se sustituyen módulos globales de Home Assistant.
"""
from copy import deepcopy
import ast
import json
from pathlib import Path
import re

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from test_app import HEADERS, client as client, items, product


ROOT = Path(__file__).resolve().parents[1]
# Contrato congelado, deliberadamente independiente de backup.COLUMNS y db.SCHEMA.
LEGACY_COLUMNS = {
    "categories": {"id", "name", "sort_order", "is_frozen"},
    "supermarkets": {"id", "name"},
    "products": {"id", "name", "category_id", "supermarket_id", "unit", "notes", "price_cents", "active", "updated_at"},
    "price_history": {"id", "product_id", "supermarket_id", "price_cents", "recorded_at", "source", "supermarket_name_snapshot"},
    "dishes": {"id", "name", "notes"},
    "dish_ingredients": {"dish_id", "product_id", "quantity"},
    "menu_entries": {"id", "date", "slot", "text", "dish_id", "position"},
    "shopping_items": {"id", "product_id", "supermarket_id", "unit", "quantity", "checked", "note", "unit_price_cents"},
}


def ok(response, status=200):
    assert response.status_code == status, response.text
    return response.json()


def tables(client):
    return ok(client.get("/api/backup"))["tables"]


def canonical(data):
    return {table: sorted(json.dumps(row, sort_keys=True, ensure_ascii=False) for row in rows)
            for table, rows in data.items()}


def assert_tables(client, expected):
    assert canonical(tables(client)) == canonical(expected)
    # Leer SQLite directamente: no basta con que el exportador conserve las claves.
    with client.app.state.database.connect() as connection:
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert names - {"sqlite_sequence"} == set(LEGACY_COLUMNS)
        for table, columns in LEGACY_COLUMNS.items():
            assert {row[1] for row in connection.execute(f"PRAGMA table_info({table})")} == columns
        stored = {table: [dict(row) for row in connection.execute(f"SELECT * FROM {table}")]
                  for table in LEGACY_COLUMNS}
        assert canonical(stored) == canonical(expected)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4


def brand(client, name):
    return ok(client.post("/api/supermarkets", json={"name": name}), 201)


def generic(client):
    return next(row for row in ok(client.get("/api/supermarkets")) if row["name"] == "Sin especificar")


def edit_payload(p, **changes):
    return {**{key: p[key] for key in ("name", "category_id", "supermarket_id", "unit", "notes", "price_cents")}, **changes}


def assert_brand_error(response, status=409):
    detail = ok(response, status)["detail"]
    assert re.search(r"\bmarcas?\b", detail, re.IGNORECASE), detail
    assert not re.search(r"\bsupermercados?\b", detail, re.IGNORECASE), detail


def test_brand_crud_keeps_legacy_routes_bootstrap_and_storage(client):
    before = tables(client)
    created = brand(client, "Marca ficticia Álamo")
    assert set(created) == {"id", "name"}
    assert created in ok(client.get("/api/supermarkets"))
    bootstrap = ok(client.get("/api/bootstrap"))
    assert created in bootstrap["supermarkets"]
    assert "brands" not in bootstrap and "marcas" not in bootstrap
    renamed = ok(client.put(f"/api/supermarkets/{created['id']}", json={"name": "Marca ficticia Pino"}))
    assert renamed == {"id": created["id"], "name": "Marca ficticia Pino"}
    expected = deepcopy(before)
    expected["supermarkets"].append(renamed)
    assert_tables(client, expected)
    assert ok(client.delete(f"/api/supermarkets/{created['id']}")) == {"deleted": True, "reassigned_products": 0}
    assert created["id"] not in {row["id"] for row in ok(client.get("/api/supermarkets"))}
    assert_tables(client, before)


def test_same_product_in_two_brands_requires_explicit_choice_without_writes(client):
    first_brand = brand(client, "Marca ficticia A")
    second_brand = brand(client, "Marca ficticia B")
    first = product(client, "Leche de prueba", price=125, supermarket_id=first_brand["id"])
    second = product(client, "Leche de prueba", price=175, supermarket_id=second_brand["id"])
    before = tables(client)
    matches = ok(client.get("/api/products/matches", params={"name": first["name"]}))
    assert matches["status"] == "choose"
    assert {(p["id"], p["supermarket_id"], p["supermarket_name"]) for p in matches["matches"]} == {
        (first["id"], first_brand["id"], first_brand["name"]),
        (second["id"], second_brand["id"], second_brand["name"]),
    }
    conflict = ok(client.post("/api/shopping/quick-add", json={"name": first["name"]}), 409)
    assert conflict["status"] == "choose"
    assert {p["id"] for p in conflict["matches"]} == {first["id"], second["id"]}
    assert_tables(client, before)
    chosen = ok(client.post("/api/shopping/quick-add", json={
        "name": second["name"], "product_id": second["id"], "quantity": "2.5",
    }), 201)
    assert chosen["created"] is False
    assert chosen["product"]["id"] == second["id"]
    assert chosen["shopping"]["total_cents"] == 438
    line, = items(chosen["shopping"])
    assert (line["product_id"], line["supermarket_id"], line["supermarket_name"], line["quantity"]) == (
        second["id"], second_brand["id"], second_brand["name"], 2.5,
    )
    assert tables(client)["products"] == before["products"]
    assert tables(client)["price_history"] == before["price_history"]
    after_selection = tables(client)
    duplicate = client.post("/api/products", json=edit_payload(second, name=second["name"].upper()))
    assert_brand_error(duplicate)
    assert_tables(client, after_selection)


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
@pytest.mark.parametrize("used", [False, True], ids=["empty", "used"])
def test_generic_brand_is_protected_and_errors_say_marca(client, method, used):
    reserved = generic(client)
    assert reserved["is_system"] is True
    if used:
        product(client, "Producto de prueba sin marca", supermarket_id=reserved["id"])
    before = tables(client)
    kwargs = {"json": {"name": "No renombrar"}} if method == "PUT" else {}
    assert_brand_error(client.request(method, f"/api/supermarkets/{reserved['id']}", **kwargs))
    assert generic(client) == reserved
    assert_tables(client, before)


@pytest.mark.parametrize("method", ["POST", "PUT"])
def test_duplicate_brand_name_has_new_label_and_rolls_back(client, method):
    brand(client, "Marca ficticia Piña")
    target = brand(client, "Marca ficticia Cerezo")
    before = tables(client)
    route = "/api/supermarkets" + (f"/{target['id']}" if method == "PUT" else "")
    assert_brand_error(client.request(method, route, json={"name": " MARCA FICTICIA PIÑA "}))
    assert_tables(client, before)


def test_brand_deletion_collision_mentions_marca_and_preserves_every_table(client):
    target = brand(client, "Marca ficticia con colisión")
    product(client, "Atún de prueba", supermarket_id=generic(client)["id"])
    p = product(client, "ATÚN DE PRUEBA", supermarket_id=target["id"])
    ok(client.post("/api/shopping/items", json={"product_id": p["id"], "quantity": "1.5"}), 201)
    before = tables(client)
    assert_brand_error(client.delete(f"/api/supermarkets/{target['id']}"))
    assert_tables(client, before)


@pytest.mark.parametrize("checked", [False, True], ids=["pending", "purchased"])
def test_brand_and_both_price_edits_sync_real_lines_without_losing_state(client, checked):
    original_brand = brand(client, "Marca ficticia anterior")
    next_brand = brand(client, "Marca ficticia siguiente")
    p = product(client, "Arroz de prueba", price=500, supermarket_id=original_brand["id"])
    added = ok(client.post("/api/shopping/items", json={
        "product_id": p["id"], "quantity": "2.5", "note": "Nota sintética conservada",
    }), 201)
    initial, = items(added)
    ok(client.patch(f"/api/shopping/items/{initial['id']}", json={"checked": checked}))

    def assert_line(price):
        shopping = ok(client.get("/api/shopping"))
        line, = items(shopping)
        assert (line["id"], line["product_id"], line["quantity"], line["checked"], line["note"]) == (
            initial["id"], p["id"], 2.5, checked, initial["note"],
        )
        assert (line["supermarket_id"], line["supermarket_name"], line["unit_price_cents"], line["unit"]) == (
            next_brand["id"], next_brand["name"], price, p["unit"],
        )
        with client.app.state.database.connect() as connection:
            stored = dict(connection.execute("SELECT * FROM shopping_items WHERE id=?", (initial["id"],)).fetchone())
        assert stored == {
            "id": initial["id"], "product_id": p["id"], "supermarket_id": next_brand["id"], "unit": p["unit"],
            "quantity": "2.5", "checked": int(checked), "note": initial["note"], "unit_price_cents": price,
        }

    changed = ok(client.put(f"/api/products/{p['id']}", json=edit_payload(
        p, supermarket_id=next_brand["id"], price_cents=650,
    )))
    assert_line(650)
    assert [h["supermarket_name"] for h in changed["price_history"]] == [next_brand["name"], original_brand["name"]]
    changed = ok(client.post(f"/api/products/{p['id']}/price", json={"price_cents": 675}))
    assert_line(675)
    assert [h["price_cents"] for h in changed["price_history"]] == [675, 650, 500]
    next_brand = ok(client.put(f"/api/supermarkets/{next_brand['id']}", json={"name": "Marca ficticia renombrada"}))
    assert_line(675)


@pytest.fixture
def legacy_v3():
    """Copia sintética independiente con IDs no consecutivos y nombres heredados."""
    stamp = "2026-10-14T12:00:00+00:00"
    return {
        "format": "menu-compra", "version": 3, "exported_at": stamp,
        "tables": {
            "categories": [
                {"id": 41, "name": "Sin especificar", "sort_order": 110, "is_frozen": 0},
                {"id": 43, "name": "Categoría sintética", "sort_order": 30, "is_frozen": 0},
            ],
            "supermarkets": [
                {"id": 51, "name": "Sin especificar"},
                {"id": 72, "name": "Supermercado ficticio Álamo"},
            ],
            "products": [{
                "id": 101, "name": "Producto del supermercado ficticio", "category_id": 43,
                "supermarket_id": 72, "unit": "kg", "notes": "Notas: supermercado ficticio", "price_cents": 325,
                "active": 1, "updated_at": stamp,
            }],
            "price_history": [
                {"id": 201, "product_id": 101, "supermarket_id": 51, "price_cents": 300,
                 "recorded_at": stamp, "source": "alta", "supermarket_name_snapshot": "Supermercado histórico ficticio"},
                {"id": 207, "product_id": 101, "supermarket_id": 72, "price_cents": 325,
                 "recorded_at": stamp, "source": "edición", "supermarket_name_snapshot": None},
            ],
            "dishes": [{"id": 301, "name": "Plato del supermercado ficticio", "notes": "Receta sintética conservada"}],
            "dish_ingredients": [{"dish_id": 301, "product_id": 101, "quantity": "0.5"}],
            "menu_entries": [{
                "id": 401, "date": "2026-10-19", "slot": "lunch", "text": "Plato del supermercado ficticio",
                "dish_id": 301, "position": 2,
            }],
            "shopping_items": [{
                "id": 501, "product_id": 101, "supermarket_id": 72, "unit": "kg", "quantity": "2.5",
                "checked": 1, "note": "Nota del supermercado ficticio", "unit_price_cents": 325,
            }],
        },
    }


def test_legacy_v3_round_trip_and_restart_preserve_all_keys_ids_values_and_names(client, legacy_v3):
    brand(client, "Marca temporal que la restauración debe reemplazar")
    restored = ok(client.post("/api/restore", json=legacy_v3))
    assert restored == {"restored": True, "counts": {name: len(rows) for name, rows in legacy_v3["tables"].items()}}
    assert_tables(client, legacy_v3["tables"])
    exported = ok(client.get("/api/backup"))
    assert set(exported) == {"format", "version", "exported_at", "tables"}
    assert exported["format"] == "menu-compra" and exported["version"] == 3
    assert set(exported["tables"]) == set(LEGACY_COLUMNS)
    for table, rows in exported["tables"].items():
        assert rows, table
        assert all(set(row) == LEGACY_COLUMNS[table] for row in rows), table
    assert canonical(exported["tables"]) == canonical(legacy_v3["tables"])
    ok(client.post("/api/restore", json=exported))
    assert_tables(client, legacy_v3["tables"])
    # Ejercitar el arranque real sobre esta misma base, no una proyección del JSON.
    with TestClient(create_app(client.app.state.database.path.parent, development=True), headers=HEADERS) as restarted:
        assert_tables(restarted, legacy_v3["tables"])
        p = ok(restarted.get("/api/products/101"))
        assert p["supermarket_name"] == "Supermercado ficticio Álamo"
        assert [h["supermarket_name"] for h in p["price_history"]] == [
            "Supermercado ficticio Álamo", "Supermercado histórico ficticio",
        ]
        assert p["price_history"][-1]["supermarket_deleted"] is True
        line, = items(ok(restarted.get("/api/shopping")))
        assert line["supermarket_name"] == "Supermercado ficticio Álamo"
        assert line["checked"] is True and line["quantity"] == 2.5


@pytest.mark.parametrize("damage", ["snapshot", "missing-supermarkets", "history-brand"])
def test_invalid_legacy_v3_restore_still_rolls_back_every_table(client, legacy_v3, damage):
    ok(client.post("/api/restore", json=legacy_v3))
    before = tables(client)
    invalid = deepcopy(legacy_v3)
    if damage == "snapshot":
        invalid["tables"]["price_history"][0]["supermarket_name_snapshot"] = 123
    elif damage == "missing-supermarkets":
        invalid["tables"]["supermarkets"] = []
    else:
        invalid["tables"]["price_history"][-1]["supermarket_id"] = 51
    response = client.post("/api/restore", json=invalid)
    assert ok(response, 422)["detail"] == "Copia no válida. No se ha modificado ningún dato."
    assert_tables(client, before)


@pytest.mark.parametrize("relative", [
    "menu_compra/app/main.py", "menu_compra/app/backup.py",
    "custom_components/menu_compra/api.py", "custom_components/menu_compra/telegram.py",
])
def test_runtime_messages_use_marca_not_supermercado_without_renaming_legacy_keys(relative):
    """Solo mensajes de ejecución: no SQL, claves JSON, identificadores ni datos."""
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    messages = []
    for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
        name = call.func.id if isinstance(call.func, ast.Name) else getattr(call.func, "attr", "")
        if name in {"HTTPException", "ValueError", "ChoiceRequired", "_say"}:
            # Para _say se ignora su primer argumento (destinatario), no sus textos.
            args = call.args[1:] if name == "_say" else call.args
            for arg in args:
                if isinstance(arg, (ast.Constant, ast.JoinedStr)):
                    messages.extend(node.value for node in ast.walk(arg)
                                    if isinstance(node, ast.Constant) and isinstance(node.value, str))
        elif name == "JSONResponse" and call.args and isinstance(call.args[0], ast.Dict):
            for key, value in zip(call.args[0].keys, call.args[0].values):
                if isinstance(key, ast.Constant) and key.value == "detail" and isinstance(value, ast.Constant):
                    if isinstance(value.value, str):
                        messages.append(value.value)
    assert messages, f"No se han inspeccionado mensajes en {relative}"
    assert any(re.search(r"\bmarcas?\b", text, re.IGNORECASE) for text in messages), relative
    obsolete = [text for text in messages if re.search(r"\bsupermercados?\b", text, re.IGNORECASE)]
    assert obsolete == [], f"Textos visibles antiguos en {relative}: {obsolete}"
