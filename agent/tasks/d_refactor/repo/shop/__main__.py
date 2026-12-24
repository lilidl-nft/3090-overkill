from shop import catalog, invoice, orders, report


def main():
    catalog.add_product("pen", "Pen", 1.25, 100)
    catalog.add_product("book", "Notebook", 7.4, 12)
    catalog.add_product("bag", "Backpack", 49.99, 3)
    first = orders.place_order("Ana", [("pen", 20), ("book", 2)], coupon="BULK")
    second = orders.place_order("Bruno", [("bag", 1), ("pen", 3)], coupon="TEN")
    third = orders.place_order("Ana", [("book", 8)])
    orders.cancel_order(third)
    for order_id in (first, second, third):
        print(invoice.render_invoice(order_id))
        print()
    for customer, amount in report.revenue_by_customer():
        print(f"{customer}: {amount:.2f}")
    print("Low stock:", ", ".join(report.low_stock()))


if __name__ == "__main__":
    main()
