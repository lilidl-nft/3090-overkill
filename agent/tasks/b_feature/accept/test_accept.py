import unittest
from calc import CalcError, evaluate as ev


class T(unittest.TestCase):
    def err(self, src, env=None, pos=None):
        with self.assertRaises(CalcError) as cm: ev(src, env)
        if pos is not None: self.assertEqual(cm.exception.pos, pos, src)

    def test_power(self):
        for s, v in {"-2 ** 2": -4, "2 ** -1": .5, "2 ** 3 ** 2": 512, "2 * 3 ** 2": 18, "(-2) ** 2": 4, "2 ** -2 ** 2": 2 ** -4, "--2": 2}.items():
            self.assertEqual(ev(s), v, s)

    def test_compare(self):
        for s, v in {"1 < 2": True, "1 + 1 == 2": True, "3 > 2 > 1": True, "3 > 2 > 2": False, "1 < 3 <= 2": False, "2 != 2": False, "5 >= 5 == 5": True}.items():
            self.assertIs(ev(s), v, s)

    def test_conditional(self):
        self.assertEqual(ev("x == 0 ? 0 : 10 / x", {"x": 0}), 0)
        self.assertEqual(ev("x == 0 ? 0 : 10 / x", {"x": 5}), 2)
        self.assertEqual(ev("0 ? 1 : 0 ? 2 : 3"), 3)
        self.assertEqual(ev("1 ? nope : 3" .replace("1 ?", "0 ?")), 3)
        self.assertEqual(ev("1 ? 2 : nope(1)"), 2)
        self.assertEqual(ev("1 ? 2 : abs(1, 2)"), 2)
        self.assertEqual(ev("1 ? (0 ? 1/0 : 4) : 1/0"), 4)
        self.assertEqual(ev("(1 < 2 ? 3 : 4) * 2"), 6)
        self.err("1 ? 2 : (3"); self.err("1 ? 2"); self.err("1 ? 2 : "); self.err("0 ? 2 + : 3")

    def test_calls(self):
        self.assertEqual(ev("min(3, 1 + 1, 9)"), 2); self.assertEqual(ev("max(4)"), 4)
        self.assertEqual(ev("abs(-3) ** 2"), 9); self.assertEqual(ev("round(2.567, 1 + 1)"), 2.57)
        self.assertEqual(ev("min(min, 3)", {"min": 7}), 3); self.assertEqual(ev("min + 1", {"min": 7}), 8)
        self.assertEqual(ev("max(1 < 2 ? 5 : 6, 4)"), 5)

    def test_call_errors(self):
        self.err("1 + abs()", pos=4); self.err("2*min()", pos=2); self.err("round(1,2,3)", pos=0)
        self.err("1 + foo(2)", pos=4); self.err("min(1,)"); self.err("min(,1)"); self.err("min(1"); self.err("x(1)", {"x": 2}, 0)
        self.err("min + 1", pos=0)

    def test_unfinished(self):
        for s in ("", "1 +", "2 **", "(", "1 <", "min(", "-", "1 ? "): self.err(s)
        for s in ("1 = 2", "1 ! 2", "1 2", "1 , 2", "1 : 2"): self.err(s)

    def test_old(self):
        self.assertEqual(ev("2 + 3 * (4 - 1)"), 11); self.err("1 + y", pos=4); self.err("1 $ 2", pos=2)
        self.assertEqual(ev("8 / 2 / 2"), 2); self.assertIsInstance(ev("2 * 3"), int)
        with self.assertRaises(ZeroDivisionError): ev("1 / 0")


if __name__ == "__main__":
    unittest.main()
