import unittest
from cachekit import TTLCache


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class BasicTest(unittest.TestCase):
    def test_roundtrip(self):
        c = TTLCache(2, 10, Clock())
        c.set("a", 1)
        self.assertEqual(c.get("a"), 1)

    def test_rewritten_key_survives(self):
        c = TTLCache(2, 10, Clock())
        c.set("a", 1)
        c.set("b", 2)
        c.set("a", 3)
        c.set("c", 4)
        self.assertEqual(c.get("a"), 3)


if __name__ == "__main__":
    unittest.main()
