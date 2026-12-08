"""Обработчики заказов на настоящей временной базе: расчёт, отказы, повторные действия."""
import pytest

from conftest import snapshot
from src import order_handlers as orders
from src import read_handlers as read


def buy(storage, user="student_01", product="bottle", size="one_size", quantity=1):
    return orders.create_order(storage, user, product, size, quantity)


def balance(storage, user="student_01"):
    return read.get_coin_balance(storage, user)["data"]["balance"]


def stock(storage, product, size):
    return read.get_product(storage, product)["data"]["stock"][size]


# --- расчёт и успешная покупка ---------------------------------------------

def test_purchase_writes_order_balance_and_stock(storage):
    result = buy(storage)
    assert result["ok"] is True
    assert result["data"]["status"] == "created"
    assert result["data"]["total_price"] == 150
    assert balance(storage) == 850
    assert stock(storage, "bottle", "one_size") == 11
    status = read.get_order_status(storage, result["data"]["order_id"])
    assert status["data"]["status"] == "created"


def test_two_bottles_total_300(storage):
    result = buy(storage, quantity=2)
    assert result["data"]["total_price"] == 300
    assert balance(storage) == 700
    assert stock(storage, "bottle", "one_size") == 10


# --- отказы не меняют данные ------------------------------------------------

@pytest.mark.parametrize(
    "args, code",
    [
        (("missing_user", "bottle", "one_size", 1), "USER_NOT_FOUND"),
        (("student_01", "missing_product", "one_size", 1), "PRODUCT_NOT_FOUND"),
        (("student_01", "hoodie", "XXL", 1), "OUT_OF_STOCK"),
        (("student_01", "hoodie", "XL", 2), "OUT_OF_STOCK"),
        (("student_01", "bottle", "one_size", 3), "USER_LIMIT_EXCEEDED"),
        (("student_poor", "hoodie", "M", 1), "INSUFFICIENT_COINS"),
    ],
)
def test_refusal_returns_code_and_leaves_tables_unchanged(storage, args, code):
    before = snapshot(storage)
    result = orders.create_order(storage, *args)
    after = snapshot(storage)
    assert result["ok"] is False
    assert result["error"]["code"] == code
    assert before == after  # products, stock, users и orders прежние


def test_unknown_user_and_unknown_product_gives_user_not_found(storage):
    result = orders.create_order(storage, "nobody", "nothing", "one_size", 1)
    assert result["error"]["code"] == "USER_NOT_FOUND"


def test_balance_read_does_not_create_user(storage):
    before = snapshot(storage)
    result = read.get_coin_balance(storage, "nobody")
    assert result["error"]["code"] == "USER_NOT_FOUND"
    assert snapshot(storage) == before


def test_limit_counts_all_sizes_and_picked_up_orders(storage):
    first = buy(storage, product="tshirt", size="S", quantity=1)
    orders.confirm_pickup(storage, first["data"]["order_id"])  # выданный заказ тоже в лимите
    buy(storage, product="tshirt", size="M", quantity=1)  # другой размер: суммарно 2 из 2
    third = buy(storage, product="tshirt", size="L", quantity=1)
    assert third["error"]["code"] == "USER_LIMIT_EXCEEDED"


def test_cancel_frees_the_limit(storage):
    first = buy(storage, product="hoodie", size="M")  # лимит худи 1
    assert buy(storage, product="hoodie", size="S")["error"]["code"] == "USER_LIMIT_EXCEEDED"
    orders.cancel_order(storage, first["data"]["order_id"])
    assert buy(storage, product="hoodie", size="S")["ok"] is True


# --- повторные действия с заказом -------------------------------------------

def test_repeat_cancel_refunds_coins_only_once(storage):
    order_id = buy(storage)["data"]["order_id"]
    assert balance(storage) == 850 and stock(storage, "bottle", "one_size") == 11

    first = orders.cancel_order(storage, order_id)
    assert first["ok"] is True and first["data"]["status"] == "cancelled"
    assert balance(storage) == 1000 and stock(storage, "bottle", "one_size") == 12

    before = snapshot(storage)
    second = orders.cancel_order(storage, order_id)
    assert second["ok"] is False
    assert second["error"]["code"] == "ORDER_STATUS_ERROR"
    assert snapshot(storage) == before
    assert balance(storage) == 1000  # не 1150
    assert stock(storage, "bottle", "one_size") == 12  # не 13


def test_cancel_returns_saved_total_not_current_price(storage):
    order_id = buy(storage, quantity=2)["data"]["order_id"]  # 300 коинов
    storage.connection.execute("UPDATE products SET price_coins = 999 WHERE id = 'bottle'")
    storage.connection.commit()
    orders.cancel_order(storage, order_id)
    assert balance(storage) == 1000  # вернулось 300 из заказа, а не 2 * 999


def test_pickup_changes_only_status(storage):
    order_id = buy(storage)["data"]["order_id"]
    before = snapshot(storage)
    result = orders.confirm_pickup(storage, order_id)
    after = snapshot(storage)
    assert result["data"]["status"] == "picked_up"
    assert before["users"] == after["users"]
    assert before["stock"] == after["stock"]
    assert before["products"] == after["products"]
    assert before["orders"] != after["orders"]


def test_cancel_after_pickup_is_refused(storage):
    order_id = buy(storage)["data"]["order_id"]
    orders.confirm_pickup(storage, order_id)
    before = snapshot(storage)
    result = orders.cancel_order(storage, order_id)
    assert result["error"]["code"] == "ORDER_STATUS_ERROR"
    assert snapshot(storage) == before


def test_pickup_after_cancel_and_repeat_pickup_are_refused(storage):
    cancelled = buy(storage)["data"]["order_id"]
    orders.cancel_order(storage, cancelled)
    assert orders.confirm_pickup(storage, cancelled)["error"]["code"] == "ORDER_STATUS_ERROR"

    picked = buy(storage)["data"]["order_id"]
    assert orders.confirm_pickup(storage, picked)["ok"] is True
    assert orders.confirm_pickup(storage, picked)["error"]["code"] == "ORDER_STATUS_ERROR"


def test_unknown_order_is_order_not_found(storage):
    before = snapshot(storage)
    assert read.get_order_status(storage, "nope")["error"]["code"] == "ORDER_NOT_FOUND"
    assert orders.cancel_order(storage, "nope")["error"]["code"] == "ORDER_NOT_FOUND"
    assert orders.confirm_pickup(storage, "nope")["error"]["code"] == "ORDER_NOT_FOUND"
    assert snapshot(storage) == before


# --- транзакция --------------------------------------------------------------

def test_failed_write_rolls_back_the_whole_purchase(storage):
    # Запись заказа проходит, а списание коинов не удаётся (у student_poor 20, а стоит 500).
    # Транзакция обязана откатить и заказ: сохраняться должно всё или ничего.
    before = snapshot(storage)
    with pytest.raises(RuntimeError):
        storage.create_order("student_poor", "hoodie", "M", 1, 500)
    assert snapshot(storage) == before
    assert storage.get_order is not None  # метод на месте; заказов в таблице нет:
    assert before["orders"] == []


# --- чтение ------------------------------------------------------------------

def test_list_products_in_id_order_with_stock(storage):
    data = read.list_products(storage)["data"]["products"]
    assert [p["id"] for p in data] == ["bottle", "hoodie", "stickers", "tote", "tshirt"]
    hoodie = next(p for p in data if p["id"] == "hoodie")
    assert hoodie["stock"] == {"L": 2, "M": 5, "S": 3, "XL": 1}
