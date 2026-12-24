from decimal import Decimal

from shop import catalog, pricing


def place_order(store, customer, items, coupon=None):
    """items: list of (sku, qty). Prices are frozen at order time. All or nothing."""
    pricing.check_coupon(coupon)
    lines, needed = [], {}
    for sku, qty in items:
        if qty <= 0:
            raise ValueError("quantity must be positive")
        product = catalog.get_product(store, sku)
        needed[sku] = needed.get(sku, 0) + qty
        if product["stock"] < needed[sku]:
            raise ValueError(f"not enough stock for {sku}")
        lines.append({"sku": sku, "name": product["name"], "qty": qty, "price": product["price"]})
    for sku, qty in needed.items():
        store.products[sku]["stock"] -= qty
    order_id = store.next_id
    store.next_id += 1
    store.orders[order_id] = {"id": order_id, "customer": customer, "lines": lines, "coupon": coupon, "status": "open"}
    return order_id


def order_total(store, order_id):
    order = store.orders[order_id]
    return sum((pricing.line_total(l["price"], l["qty"], order["coupon"]) for l in order["lines"]), Decimal("0.00"))


def cancel_order(store, order_id):
    order = store.orders[order_id]
    if order["status"] == "cancelled":
        return
    order["status"] = "cancelled"
    for line in order["lines"]:
        catalog.get_product(store, line["sku"])["stock"] += line["qty"]
