"""Order status lookups for ShopLite."""

ORDERS = {
    "A1001": {"status": "shipped", "days_since_delivery": None},
    "A1002": {"status": "delivered", "days_since_delivery": 20},
}


def order_status(order_id: str) -> str:
    order = ORDERS.get(order_id)
    return order["status"] if order else "not found"
