import unittest

from generate import EXTRAS, generate


class TestGenerate(unittest.TestCase):
    def test_same_seed_gives_same_program(self):
        self.assertEqual(generate(7), generate(7))

    def test_seeds_give_different_programs(self):
        self.assertEqual(len({generate(seed) for seed in range(100)}), 100)

    def test_every_program_has_one_stop_line(self):
        for seed in range(100):
            self.assertEqual(generate(seed).count("// STOP"), 1)

    def test_extras_show_up_in_some_programs(self):
        marks = {"structs": "= Point(", "optionals": "? nil :", "enums": "? Color.", "sizes": "(truncatingIfNeeded:", "floats": "= Float(", "tuples": "var q", "minus": "let m", "branches": "var w", "inout": "update(&u"}
        self.assertEqual(set(marks), set(EXTRAS))
        for extra, mark in marks.items():
            programs = [generate(seed, [extra]) for seed in range(20)]
            self.assertTrue(any(mark in program for program in programs), extra)

    def test_extras_are_off_by_default(self):
        for seed in range(100):
            for word in ("Point", "Color", "nil", "truncating", "Float", "var q", "let m", "update", "else", "switch"):
                self.assertNotIn(word, generate(seed))


if __name__ == "__main__":
    unittest.main()
