"""Run with python3 -B -m unittest -v."""

import unittest

from recent import recent


class RecentTest(unittest.TestCase):
    def test_generator(self):
        self.assertEqual(recent(iter(range(5)), 2), [3, 4])

    def test_zero(self):
        self.assertEqual(recent(iter(range(5)), 0), [], "zero capacity returns no entries")

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            recent(iter(range(5)), -1)
