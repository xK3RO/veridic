import unittest

from shrink import shrink


class TestShrink(unittest.TestCase):
    def test_keeps_only_the_line_that_matters(self):
        self.assertEqual(shrink(["a", "bad", "c"], lambda lines: "bad" in lines), ["bad"])

    def test_drops_a_whole_block(self):
        lines = ["if x {", "    y", "}", "bad"]
        self.assertEqual(shrink(lines, lambda lines: "bad" in lines), ["bad"])

    def test_can_unwrap_a_block(self):
        lines = ["if x {", "bad", "}"]
        self.assertEqual(shrink(lines, lambda lines: "bad" in lines), ["bad"])

    def test_keeps_lines_that_are_needed_together(self):
        def still_fails(lines):
            return "one" in lines and "two" in lines
        self.assertEqual(shrink(["one", "x", "two"], still_fails), ["one", "two"])


if __name__ == "__main__":
    unittest.main()
