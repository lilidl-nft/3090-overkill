from shop import catalog
from shop.db import DB


def place_order(customer, items, coupon=None):
    """items: list of (sku, qty). Prices are frozen at order time. All or nothing."""
    lines = []
    for sku, qty in items:
        if qty <= 0:
            raise ValueError("quantity must be positive")
        product = catalog.get_product(sku)
        if product["stock"] < qty:
            raise ValueError(f"not enough stock for {sku}")
        product["stock"] -= qty
        lines.append({"sku": sku, "name": product["name"], "qty": qty, "price": product["price"]})
    if coupon not in (None, "TEN", "BULK"):
        raise ValueError(f"unknown coupon {coupon}")
    order_id = DB["next_id"]
    DB["next_id"] += 1
    DB["orders"][order_id] = {"id": order_id, "customer": customer, "lines": lines, "coupon": coupon, "status": "open"}
    return order_id


def order_total(order_id):
    order = DB["orders"][order_id]
    total = 0.0
    for line in order["lines"]:
        amount = line["price"] * line["qty"]
        if order["coupon"] == "TEN":
            amount = amount * 0.9
        elif order["coupon"] == "BULK" and line["qty"] >= 10:
            amount = amount * 0.8
        total += round(amount, 2)
    return round(total, 2)


def cancel_order(order_id):
    order = DB["orders"][order_id]
    if order["status"] == "cancelled":
        return
    order["status"] = "cancelled"
    for line in order["lines"]:
        catalog.get_product(line["sku"])["stock"] += line["qty"]
