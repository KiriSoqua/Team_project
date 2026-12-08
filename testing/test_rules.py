"""Правила Лавки без базы и без MCP: только числа и словари."""
import pytest

from src import domain

HOODIE = {"id": "hoodie", "price_coins": 500, "user_limit": 1, "stock": {"S": 3, "M": 5, "L": 2, "XL": 1}}
BOTTLE = {"id": "bottle", "price_coins": 150, "user_limit": 2, "stock": {"one_size": 12}}


def test_two_bottles_cost_300():
    assert domain.calculate_total(150, 2) == 300


def test_total_is_price_times_quantity_and_integer():
    total = domain.calculate_total(250, 3)
    assert total == 750
    assert isinstance(total, int)


def test_purchase_allowed_returns_none():
    assert domain.purchase_error(BOTTLE, "one_size", 1, balance=1000, already_owned=0, total=150) is None


def test_unknown_size_is_out_of_stock():
    assert domain.purchase_error(HOODIE, "XXL", 1, balance=1000, already_owned=0, total=500) == "OUT_OF_STOCK"


def test_quantity_above_stock_is_out_of_stock():
    # В наличии одно худи XL: два взять нельзя.
    assert domain.purchase_error(HOODIE, "XL", 2, balance=5000, already_owned=0, total=1000) == "OUT_OF_STOCK"


def test_limit_counts_already_owned_units():
    # Лимит бутылок 2: одна уже куплена, ещё две -> 3 > 2.
    assert domain.purchase_error(BOTTLE, "one_size", 2, balance=1000, already_owned=1, total=300) == "USER_LIMIT_EXCEEDED"
    # Ровно до лимита (1 + 1 = 2) разрешено.
    assert domain.purchase_error(BOTTLE, "one_size", 1, balance=1000, already_owned=1, total=150) is None


def test_insufficient_coins():
    assert domain.purchase_error(HOODIE, "M", 1, balance=20, already_owned=0, total=500) == "INSUFFICIENT_COINS"


def test_exact_balance_is_enough():
    assert domain.purchase_error(BOTTLE, "one_size", 1, balance=150, already_owned=0, total=150) is None


def test_check_order_stock_before_limit_before_coins():
    # Нарушены все три условия сразу: первым должен вернуться OUT_OF_STOCK.
    assert domain.purchase_error(HOODIE, "XXL", 1, balance=0, already_owned=1, total=500) == "OUT_OF_STOCK"
    # Остаток есть, лимит и коины нарушены: USER_LIMIT_EXCEEDED раньше INSUFFICIENT_COINS.
    assert domain.purchase_error(HOODIE, "M", 1, balance=0, already_owned=1, total=500) == "USER_LIMIT_EXCEEDED"


def test_refund_equals_saved_total_not_current_price():
    saved_total = 300  # заказ из двух бутылок по 150
    assert domain.refund_amount(saved_total) == 300


@pytest.mark.parametrize(
    "status, expected",
    [("created", True), ("cancelled", False), ("picked_up", False)],
)
def test_can_cancel_only_created(status, expected):
    assert domain.can_cancel({"status": status}) is expected


@pytest.mark.parametrize(
    "status, expected",
    [("created", True), ("cancelled", False), ("picked_up", False)],
)
def test_can_pickup_only_created(status, expected):
    assert domain.can_pickup({"status": status}) is expected
