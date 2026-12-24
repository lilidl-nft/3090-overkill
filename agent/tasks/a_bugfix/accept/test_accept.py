import unittest
from cachekit import TTLCache


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


class T(unittest.TestCase):
    def setUp(self):
        self.k = Clock()

    def test_rewrite_is_recent(self):
        c = TTLCache(2, 10, self.k); c.set("a", 1); c.set("b", 2); c.set("a", 3); c.set("c", 4)
        self.assertEqual((c.get("a"), c.get("b")), (3, None))

    def test_boundary(self):
        c = TTLCache(2, 10, self.k); c.set("a", 1)
        self.k.now = 9.99; self.assertEqual(c.get("a"), 1); self.assertIn("a", c)
        self.k.now = 10; self.assertNotIn("a", c); self.assertIsNone(c.get("a"))

    def test_expired_dropped_before_live(self):
        c = TTLCache(2, 10, self.k); c.set("old", 1); self.k.now = 5; c.set("live", 2)
        c.get("old"); self.k.now = 11; c.set("new", 3)
        self.assertEqual((c.get("live"), c.get("new")), (2, 3))

    def test_len_live(self):
        c = TTLCache(3, 10, self.k); c.set("a", 1); self.k.now = 5; c.set("b", 1); self.k.now = 10
        self.assertEqual(len(c), 1)

    def test_none_cached(self):
        c = TTLCache(3, 10, self.k); calls = []
        for _ in range(3):
            self.assertIsNone(c.get_or_compute("a", lambda: calls.append(1)))
        self.assertEqual(len(calls), 1)

    def test_failure_not_cached(self):
        c = TTLCache(3, 10, self.k)
        def boom(): raise RuntimeError
        with self.assertRaises(RuntimeError): c.get_or_compute("a", boom)
        self.assertNotIn("a", c); self.assertEqual(c.get_or_compute("a", lambda: 5), 5)

    def test_get_refreshes_recency_not_ttl(self):
        c = TTLCache(2, 10, self.k); c.set("a", 1); c.set("b", 2); self.k.now = 6; c.get("a"); c.set("c", 3)
        self.assertIsNone(c.get("b")); self.k.now = 10; self.assertIsNone(c.get("a"))

    def test_rewrite_restarts_ttl(self):
        c = TTLCache(2, 10, self.k); c.set("a", 1); self.k.now = 6; c.set("a", 2); self.k.now = 15
        self.assertEqual(c.get("a"), 2)

    def test_rewrite_when_full_evicts_nobody(self):
        c = TTLCache(2, 10, self.k); c.set("a", 1); c.set("b", 2); c.set("b", 3)
        self.assertEqual((c.get("a"), c.get("b")), (1, 3))


if __name__ == "__main__":
    unittest.main()
