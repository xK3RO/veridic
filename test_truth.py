import os
import stat
import tempfile
import unittest
from pathlib import Path

from truth import add_prints, read_truth


class TestTruth(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.chdir(self.folder.name)
        Path("build").mkdir()

    def tearDown(self):
        os.chdir(self.old)
        self.folder.cleanup()

    def fake_program(self, *lines):
        program = Path("fake")
        program.write_text("#!/bin/sh\n" + "".join(f"echo '{line}'\n" for line in lines))
        program.chmod(program.stat().st_mode | stat.S_IXUSR)
        return program

    def test_prints_go_right_above_the_stop_line(self):
        source = Path("small.swift")
        source.write_text("let a = 1\nstop()  // STOP\n")
        lines = add_prints(source, 2, ["a"]).read_text().splitlines()
        self.assertEqual(lines, ["let a = 1", 'print("TRUTH", "a", a)', "stop()  // STOP"])

    def test_other_output_is_ignored(self):
        program = self.fake_program("result 5", "TRUTH a 1", "TRUTH b two words")
        self.assertEqual(read_truth(program), {"a": "1", "b": "two words"})

    def test_first_visit_wins(self):
        program = self.fake_program("TRUTH a 1", "TRUTH a 2")
        self.assertEqual(read_truth(program), {"a": "1"})


if __name__ == "__main__":
    unittest.main()
