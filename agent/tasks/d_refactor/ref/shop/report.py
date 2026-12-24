from decimal import Decimal

from shop import orders


def revenue_by_customer(store):
    """Open orders only, highest revenue first, then by name."""
    result = {}
    for order in store.orders.values():
        if order["status"] == "open":
            result[order["customer"]] = result.get(order["customer"], Decimal("0.00")) + orders.order_total(store, order["id"])
    return sorted(result.items(), key=lambda kv: (-kv[1], kv[0]))


def low_stock(store, threshold=5):
    return sorted(p["sku"] for p in store.products.values() if p["stock"] < threshold)
