import os
import tempfile
import unittest
from pathlib import Path

from history import CHANGE, add_history, block_kind, missed_change
from verdict import same_value

PROGRAM = """func work() {
    var v0 = 1
    if v0 == 1 {
        v0 = 2
    }
    for i in 1...3 {
        p1.x = i
    }
    p1 = other
    update(&v0, 5)
    stop()  // STOP
    v0 = 9
}
"""


class TestHistory(unittest.TestCase):
    def test_prints_follow_each_change(self):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                Path("build").mkdir()
                Path("small.swift").write_text(PROGRAM)
                copy = add_history(Path("small.swift"), 11, ["p1.x", "p1.y", "v0", "v01"])
                lines = copy.read_text().splitlines()
            finally:
                os.chdir(old)
        prints = [line for line in lines if "HISTORY" in line]
        self.assertEqual(prints, [
            'print("HISTORY", "line", "v0", v0)',
            'print("HISTORY", "if", "v0", v0)',
            'print("HISTORY", "loop", "p1.x", p1.x)',
            'print("HISTORY", "line", "p1.x", p1.x)',
            'print("HISTORY", "line", "p1.y", p1.y)',
            'print("HISTORY", "line", "v0", v0)',
        ])
        self.assertEqual(lines[lines.index("        v0 = 2") + 1], prints[1])

    def test_else_and_switch_count_as_if(self):
        self.assertEqual(block_kind("    } else {"), "if")
        self.assertEqual(block_kind("    switch a % 3 {"), "if")
        for line in ("    case 0: w1 = a", "    default: w1 = b"):
            self.assertEqual(CHANGE.match(line)[1], "w1")

    def test_old_value_names_the_first_missed_change(self):
        steps = [("line", "5"), ("if", "7"), ("loop", "8")]
        self.assertEqual(missed_change(steps, "5", same_value), "if")
        self.assertEqual(missed_change(steps, "7", same_value), "loop")

    def test_other_values_are_not_old(self):
        steps = [("line", "5"), ("if", "7")]
        self.assertIsNone(missed_change(steps, "7", same_value))
        self.assertIsNone(missed_change(steps, "99", same_value))
        self.assertIsNone(missed_change([], "99", same_value))


if __name__ == "__main__":
    unittest.main()
