import unittest
from calc import CalcError, evaluate


class CalcTest(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(evaluate("2 + 3 * (4 - 1)"), 11)

    def test_variable(self):
        self.assertEqual(evaluate("-x * 2", {"x": 4}), -8)

    def test_error_position(self):
        with self.assertRaises(CalcError) as cm:
            evaluate("1 + y")
        self.assertEqual(cm.exception.pos, 4)


if __name__ == "__main__":
    unittest.main()
