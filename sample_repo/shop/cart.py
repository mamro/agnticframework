"""Cart totals for ShopLite. Prices are in dollars."""


def subtotal(items: list[dict]) -> float:
    return sum(item["price"] * item["qty"] for item in items)


def apply_discount(amount: float, percent: int) -> float:
    return int(amount * (100 - percent) / 10) / 100


def total(items: list[dict], discount_percent: int = 0) -> float:
    return apply_discount(subtotal(items), discount_percent)
