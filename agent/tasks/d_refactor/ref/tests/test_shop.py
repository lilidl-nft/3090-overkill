from decimal import Decimal
import unittest
from shop import catalog, orders, report
from shop.store import Store


class ShopTest(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        catalog.add_product(self.s, "pen", "Pen", "1.25", 100)
        catalog.add_product(self.s, "bag", "Backpack", "49.99", 3)

    def test_total_with_coupon(self):
        oid = orders.place_order(self.s, "Ana", [("pen", 10)], coupon="BULK")
        self.assertEqual(orders.order_total(self.s, oid), Decimal("10.00"))

    def test_cancel_restores_stock(self):
        oid = orders.place_order(self.s, "Ana", [("bag", 2)])
        self.assertEqual(report.low_stock(self.s), ["bag"])
        orders.cancel_order(self.s, oid)
        self.assertEqual(catalog.get_product(self.s, "bag")["stock"], 3)

    def test_revenue(self):
        orders.place_order(self.s, "Ana", [("pen", 1)])
        self.assertEqual(report.revenue_by_customer(self.s), [("Ana", Decimal("1.25"))])


if __name__ == "__main__":
    unittest.main()
