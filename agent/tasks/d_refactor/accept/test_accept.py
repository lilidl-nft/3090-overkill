import ast, pathlib, subprocess, sys, unittest
from decimal import Decimal as D
from shop import catalog, invoice, orders, pricing, report
from shop.store import Store

ROOT = pathlib.Path(catalog.__file__).parent
GOLDEN = (pathlib.Path(__file__).parent / "golden.txt").read_bytes()


class T(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        catalog.add_product(self.s, "pen", "Pen", "1.25", 100)
        catalog.add_product(self.s, "bag", "Backpack", D("49.99"), 3)
        catalog.add_product(self.s, "cup", "Cup", 4, 5)

    def test_no_db_no_globals(self):
        self.assertFalse((ROOT / "db.py").exists())
        for f in ROOT.glob("*.py"):
            for n in ast.parse(f.read_text()).body:
                if isinstance(n, (ast.Assign, ast.AnnAssign)) and isinstance(n.value, ast.Call):
                    self.assertNotIn(getattr(n.value.func, "id", ""), ("Store", "dict", "list", "set", "defaultdict"), f)

    def test_independent(self):
        o = Store(); self.assertEqual(o.products, {}); self.assertEqual(o.next_id, 1)
        orders.place_order(self.s, "Ana", [("pen", 1)]); self.assertEqual((o.orders, o.next_id, self.s.next_id), ({}, 1, 2))

    def test_decimal(self):
        self.assertIsInstance(catalog.get_product(self.s, "cup")["price"], D)
        i = orders.place_order(self.s, "Ana", [("pen", 3), ("cup", 1)], coupon="TEN")
        t = orders.order_total(self.s, i); self.assertIsInstance(t, D); self.assertEqual(t, D("6.98"))
        (n, r), = report.revenue_by_customer(self.s); self.assertIsInstance(r, D); self.assertEqual((n, r), ("Ana", D("6.98")))

    def test_float_rejected(self):
        with self.assertRaises(TypeError): catalog.add_product(self.s, "x", "X", 1.5, 1)
        with self.assertRaises(TypeError): catalog.set_price(self.s, "pen", 1.5)
        self.assertNotIn("x", self.s.products); catalog.set_price(self.s, "pen", "2.50")
        self.assertEqual(catalog.get_product(self.s, "pen")["price"], D("2.50"))
        with self.assertRaises(ValueError): catalog.set_price(self.s, "pen", "-1")

    def test_pricing(self):
        lt = pricing.line_total
        self.assertEqual(lt(D("0.125"), 1, None), D("0.13")); self.assertEqual(lt(D("1.25"), 1, "TEN"), D("1.13"))
        self.assertEqual(lt(D("1.00"), 10, "BULK"), D("8")); self.assertEqual(lt(D("1.00"), 9, "BULK"), D("9"))
        with self.assertRaises(ValueError): lt(D("1"), 1, "NOPE")

    def test_rules_not_duplicated(self):
        for n in ("orders", "invoice", "report"):
            src = (ROOT / f"{n}.py").read_text()
            for w in ("0.9", "0.8", "0.1\"", "0.2\""): self.assertNotIn(w, src)

    def test_atomic(self):
        st = lambda: {k: p["stock"] for k, p in self.s.products.items()}; before = st()
        for items, c, e in (([("pen", 1), ("bag", 9)], None, ValueError), ([("pen", 1), ("zzz", 1)], None, LookupError),
                            ([("pen", 1)], "NOPE", ValueError), ([("bag", 2), ("bag", 2)], None, ValueError), ([("pen", 1), ("cup", 0)], None, ValueError)):
            with self.assertRaises(e): orders.place_order(self.s, "Ana", items, c)
            self.assertEqual(st(), before); self.assertEqual(self.s.next_id, 1); self.assertEqual(self.s.orders, {})
        i = orders.place_order(self.s, "Ana", [("bag", 1), ("bag", 2)]); self.assertEqual(st()["bag"], 0)
        orders.cancel_order(self.s, i); orders.cancel_order(self.s, i); self.assertEqual(st(), before)

    def test_invoice_and_low_stock(self):
        i = orders.place_order(self.s, "Ana", [("bag", 1)]); self.assertIn("49.99", invoice.render_invoice(self.s, i))
        self.assertEqual(report.low_stock(self.s), ["bag"]); self.assertEqual(report.low_stock(self.s, threshold=1), [])

    def test_golden(self):
        self.assertEqual(subprocess.run([sys.executable, "-m", "shop"], capture_output=True, cwd=ROOT.parent).stdout, GOLDEN)


if __name__ == "__main__":
    unittest.main()
