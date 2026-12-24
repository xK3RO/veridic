import unittest

from verdict import verdict


class TestVerdict(unittest.TestCase):
    def test_same(self):
        self.assertEqual(verdict("60", "60"), "same")

    def test_missing_is_honest(self):
        self.assertEqual(verdict("60", None), "missing")

    def test_wrong_value_is_a_lie(self):
        self.assertEqual(verdict("60", "6"), "WRONG")

    def test_decimals_can_be_written_differently(self):
        self.assertEqual(verdict("30.0", "30"), "same")
        self.assertEqual(verdict("0.1", "0.10000000000000001"), "same")
        self.assertEqual(verdict("30.5", "30"), "WRONG")

    def test_infinity_and_nan(self):
        self.assertEqual(verdict("inf", "+Inf"), "same")
        self.assertEqual(verdict("nan", "NaN"), "same")

    def test_big_integers_must_match_exactly(self):
        self.assertEqual(verdict("9007199254740993", "9007199254740992"), "WRONG")

    def test_undescribed_is_not_counted_as_wrong(self):
        self.assertEqual(verdict("5", "0", described=False), "undescribed")
        self.assertEqual(verdict("0", "0", described=False), "undescribed")
        self.assertEqual(verdict("5", None, described=False), "missing")

    def test_optionals(self):
        self.assertEqual(verdict("Optional(5)", "5"), "same")
        self.assertEqual(verdict("Optional(1.5)", "1.5"), "same")
        self.assertEqual(verdict("nil", "nil"), "same")
        self.assertEqual(verdict("Optional(5)", "nil"), "WRONG")
        self.assertEqual(verdict("nil", "0"), "WRONG")

    def test_bool_is_not_a_number(self):
        self.assertEqual(verdict("true", "true"), "same")
        self.assertEqual(verdict("true", "false"), "WRONG")


if __name__ == "__main__":
    unittest.main()
