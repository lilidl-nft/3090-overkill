import unittest
from intervals import IntervalSet as I


class T(unittest.TestCase):
    def test_all(self):
        self.assertEqual(list(I([(5, 7), (1, 3)])), [(1, 3), (5, 7)])
        self.assertEqual(list(I([(1, 3), (3, 5)])), [(1, 5)])
        self.assertEqual(list(I([(3, 5), (1, 3)])), [(1, 5)])
        self.assertEqual(list(I([(3, 5), (1, 9)])), [(1, 9)])
        self.assertEqual(list(I([(1, 9), (3, 5)])), [(1, 9)])
        s = I([(1, 4), (6, 9)])
        self.assertEqual(len(s), 6)
        self.assertEqual([p for p in range(11) if p in s], [1, 2, 3, 6, 7, 8])
        self.assertEqual(s.gaps(0, 12), [(0, 1), (4, 6), (9, 12)])
        self.assertEqual(s.gaps(1, 4), []); self.assertEqual(s.gaps(1, 6), [(4, 6)]); self.assertEqual(s.gaps(7, 10), [(9, 10)])
        self.assertEqual(s.gaps(4, 5), [(4, 5)])
        s.remove(2, 3); self.assertEqual(list(s), [(1, 2), (3, 4), (6, 9)])
        s.remove(20, 30); self.assertEqual(list(s), [(1, 2), (3, 4), (6, 9)])
        s.remove(0, 1); self.assertEqual(list(s), [(1, 2), (3, 4), (6, 9)])
        for f in (s.add, s.remove):
            with self.assertRaises(ValueError): f(2, 2)
            with self.assertRaises(ValueError): f(3, 2)
