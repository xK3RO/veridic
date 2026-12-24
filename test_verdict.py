import unittest

from verdict import verdict


class TestVerdict(unittest.TestCase):
    def test_same(self):
        self.assertEqual(verdict("60", "60"), "same")

    def test_missing_is_honest(self):
        self.assertEqual(verdict("60", None), "missing")

    def test_wrong_value_is_a_lie(self):
        self.assertEqual(verdict("60", "6"), "WRONG")


if __name__ == "__main__":
    unittest.main()
