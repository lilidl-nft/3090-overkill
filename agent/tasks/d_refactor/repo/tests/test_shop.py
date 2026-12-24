import unittest
from shop import catalog, db, orders, report


class ShopTest(unittest.TestCase):
    def setUp(self):
        db.reset()
        catalog.add_product("pen", "Pen", 1.25, 100)
        catalog.add_product("bag", "Backpack", 49.99, 3)

    def test_total_with_coupon(self):
        oid = orders.place_order("Ana", [("pen", 10)], coupon="BULK")
        self.assertEqual(orders.order_total(oid), 10.0)

    def test_cancel_restores_stock(self):
        oid = orders.place_order("Ana", [("bag", 2)])
        self.assertEqual(report.low_stock(), ["bag"])
        orders.cancel_order(oid)
        self.assertEqual(catalog.get_product("bag")["stock"], 3)

    def test_revenue(self):
        orders.place_order("Ana", [("pen", 1)])
        self.assertEqual(report.revenue_by_customer(), [("Ana", 1.25)])


if __name__ == "__main__":
    unittest.main()
