from shop import catalog, invoice, orders, report
from shop.store import Store


def main():
    store = Store()
    catalog.add_product(store, "pen", "Pen", "1.25", 100)
    catalog.add_product(store, "book", "Notebook", "7.4", 12)
    catalog.add_product(store, "bag", "Backpack", "49.99", 3)
    first = orders.place_order(store, "Ana", [("pen", 20), ("book", 2)], coupon="BULK")
    second = orders.place_order(store, "Bruno", [("bag", 1), ("pen", 3)], coupon="TEN")
    third = orders.place_order(store, "Ana", [("book", 8)])
    orders.cancel_order(store, third)
    for order_id in (first, second, third):
        print(invoice.render_invoice(store, order_id))
        print()
    for customer, amount in report.revenue_by_customer(store):
        print(f"{customer}: {amount:.2f}")
    print("Low stock:", ", ".join(report.low_stock(store)))


if __name__ == "__main__":
    main()
