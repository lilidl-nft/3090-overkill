from shop import orders
from shop.db import DB


def revenue_by_customer():
    """Open orders only, highest revenue first, then by name."""
    result = {}
    for order in DB["orders"].values():
        if order["status"] == "open":
            result[order["customer"]] = result.get(order["customer"], 0.0) + orders.order_total(order["id"])
    return sorted(result.items(), key=lambda kv: (-kv[1], kv[0]))


def low_stock(threshold=5):
    return sorted(p["sku"] for p in DB["products"].values() if p["stock"] < threshold)
