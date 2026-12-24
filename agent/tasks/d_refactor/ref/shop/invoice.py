from decimal import Decimal

from shop.pricing import line_total


def render_invoice(store, order_id):
    order = store.orders[order_id]
    out = [f"Invoice #{order['id']} - {order['customer']}"]
    total = Decimal("0.00")
    for line in order["lines"]:
        amount = line_total(line["price"], line["qty"], order["coupon"])
        total = total + amount
        out.append(f"{line['name']:<12}{line['qty']:>4} x {line['price']:>8.2f} = {amount:>9.2f}")
    out.append(f"{'TOTAL':<12}{total:>27.2f}")
    if order["status"] == "cancelled":
        out.append("CANCELLED")
    return "\n".join(out)
