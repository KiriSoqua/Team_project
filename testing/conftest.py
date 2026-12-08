"""Общая заготовка тестов: чистая временная база с учебными данными Лавки."""
from pathlib import Path

import pytest

from src.storage import Storage

SEED = Path(__file__).resolve().parents[1] / "data/seed.sql"


@pytest.fixture
def storage(tmp_path):
    store = Storage(tmp_path / "test.db", SEED)
    try:
        yield store
    finally:
        store.close()


def snapshot(storage):
    'Полное содержимое четырёх таблиц: сравнивается до и после запроса.'
    tables = {
        "products": "SELECT * FROM products ORDER BY id",
        "stock": "SELECT * FROM stock ORDER BY product_id, size",
        "users": "SELECT * FROM users ORDER BY id",
        "orders": "SELECT * FROM orders ORDER BY id",
    }
    return {
        name: [tuple(row) for row in storage.connection.execute(sql).fetchall()]
        for name, sql in tables.items()
    }
