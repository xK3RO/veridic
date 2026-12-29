import unittest

from verdict import shortest_float, verdict, wrong_sign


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

    def test_floats_are_written_as_swift_writes_them(self):
        for shown, swift in [("0.100000001", "0.1"), ("0.142857149", "0.14285715"), ("-1.00000001E-7", "-1e-07")]:
            self.assertEqual(float(shortest_float(shown)), float(swift))
        # the next Float after 0.1 is a different value
        self.assertEqual(verdict("0.1", shortest_float("0.100000009")), "WRONG")
        for same in ("nil", "NaN", "inf"):
            self.assertEqual(shortest_float(same), same)

    def test_infinity_and_nan(self):
        self.assertEqual(verdict("inf", "+Inf"), "same")
        self.assertEqual(verdict("nan", "NaN"), "same")

    def test_big_integers_must_match_exactly(self):
        self.assertEqual(verdict("9007199254740993", "9007199254740992"), "WRONG")

    def test_undescribed_is_not_counted_as_wrong(self):
        self.assertEqual(verdict("5", "0", known="undescribed"), "undescribed")
        self.assertEqual(verdict("0", "0", known="undescribed"), "undescribed")
        self.assertEqual(verdict("5", None, known="undescribed"), "missing")

    def test_comparison_only_excuses_a_wrong_value(self):
        self.assertEqual(verdict("green", "red", known="comparison"), "comparison")
        self.assertEqual(verdict("green", "green", known="comparison"), "same")
        self.assertEqual(verdict("green", None, known="comparison"), "missing")

    def test_wrong_sign(self):
        self.assertTrue(wrong_sign("5", "-5"))
        self.assertTrue(wrong_sign("Optional(-5)", "5"))
        for real, shown in [("5", "-6"), ("0", "0"), ("5", "5"), ("nil", "-5"), ("1.5", "-1.5"), ("5", "nil")]:
            self.assertFalse(wrong_sign(real, shown), (real, shown))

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
