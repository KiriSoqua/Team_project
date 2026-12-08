"""Порядок работы с заказом. Правила в domain, SQL в storage."""
from . import domain
from .errors import success, failure

PURCHASE_MESSAGES = {
    "OUT_OF_STOCK": "Недостаточно товара",
    "USER_LIMIT_EXCEEDED": "Превышен лимит товара на участника",
    "INSUFFICIENT_COINS": "Недостаточно коинов",
}


def create_order(storage, user_id, product_id, size, quantity):
    'Создание заказа: проверки в порядке правил Лавки, затем одна транзакция записи.'
    # 1. Пользователь существует.
    user = storage.get_user(user_id)
    if user is None:
        return failure("USER_NOT_FOUND", "Пользователь не найден")
    # 2. Товар существует.
    product = storage.get_product(product_id)
    if product is None:
        return failure("PRODUCT_NOT_FOUND", "Товар не найден")
    # 3-5. Остаток, лимит, коины: решает правило без SQL.
    total = domain.calculate_total(product["price_coins"], quantity)
    owned = storage.count_owned(user_id, product_id)
    code = domain.purchase_error(product, size, quantity, user["coins"], owned, total)
    if code is not None:
        return failure(code, PURCHASE_MESSAGES.get(code, "Покупка невозможна"))
    # Все проверки позади: запись заказа, списание и остаток одной транзакцией.
    order = storage.create_order(user_id, product_id, size, quantity, total)
    return success({
        "order_id": order["id"],
        "status": order["status"],
        "total_price": order["total_price"],
    })


def cancel_order(storage, order_id):
    'Отмена заказа в состоянии created: товар и коины возвращаются один раз.'
    order = storage.get_order(order_id)
    if order is None:
        return failure("ORDER_NOT_FOUND", "Заказ не найден")
    if not domain.can_cancel(order):
        return failure("ORDER_STATUS_ERROR", "Заказ нельзя отменить в состоянии " + order["status"])
    refund = domain.refund_amount(order["total_price"])
    updated = storage.cancel_order(order, refund)
    return success({"order_id": updated["id"], "status": updated["status"]})


def confirm_pickup(storage, order_id):
    'Выдача заказа в состоянии created: меняется только статус.'
    order = storage.get_order(order_id)
    if order is None:
        return failure("ORDER_NOT_FOUND", "Заказ не найден")
    if not domain.can_pickup(order):
        return failure("ORDER_STATUS_ERROR", "Заказ нельзя выдать в состоянии " + order["status"])
    updated = storage.confirm_pickup(order_id)
    return success({"order_id": updated["id"], "status": updated["status"]})
