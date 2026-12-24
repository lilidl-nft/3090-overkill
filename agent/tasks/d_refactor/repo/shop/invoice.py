from shop.db import DB


def render_invoice(order_id):
    order = DB["orders"][order_id]
    out = [f"Invoice #{order['id']} - {order['customer']}"]
    total = 0.0
    for line in order["lines"]:
        amount = line["price"] * line["qty"]
        if order["coupon"] == "TEN":
            amount = amount - amount * 0.1
        if order["coupon"] == "BULK" and line["qty"] > 9:
            amount = amount - amount * 0.2
        amount = round(amount, 2)
        total = total + amount
        out.append(f"{line['name']:<12}{line['qty']:>4} x {line['price']:>8.2f} = {amount:>9.2f}")
    out.append(f"{'TOTAL':<12}{total:>27.2f}")
    if order["status"] == "cancelled":
        out.append("CANCELLED")
    return "\n".join(out)
