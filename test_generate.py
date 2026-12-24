import unittest

from generate import generate


class TestGenerate(unittest.TestCase):
    def test_same_seed_gives_same_program(self):
        self.assertEqual(generate(7), generate(7))

    def test_seeds_give_different_programs(self):
        self.assertEqual(len({generate(seed) for seed in range(100)}), 100)

    def test_every_program_has_one_stop_line(self):
        for seed in range(100):
            self.assertEqual(generate(seed).count("// STOP"), 1)


if __name__ == "__main__":
    unittest.main()
