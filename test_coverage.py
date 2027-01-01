import unittest

from coverage import described_bytes, find_locations, is_constant, is_described, known_problem

FIRST_HALF = "[0x100, 0x104) -> DW_OP_reg0 W0, DW_OP_piece 0x8"
SECOND_HALF = "[0x100, 0x104) -> DW_OP_piece 0x8, DW_OP_reg3 RBX, DW_OP_piece 0x8"


class TestCoverage(unittest.TestCase):
    def test_a_plain_register_covers_everything(self):
        self.assertIsNone(described_bytes("[0x100, 0x104) -> DW_OP_reg0 W0"))
        self.assertTrue(is_described("[0x100, 0x104) -> DW_OP_reg0 W0", 0, 16))

    def test_pieces_can_stop_early(self):
        self.assertTrue(is_described(FIRST_HALF, 0, 8))
        self.assertFalse(is_described(FIRST_HALF, 8, 8))

    def test_an_empty_piece_is_unknown(self):
        self.assertFalse(is_described(SECOND_HALF, 0, 8))
        self.assertTrue(is_described(SECOND_HALF, 8, 8))

    def test_an_optional_needs_its_value_and_its_flag(self):
        flag_only = "DW_OP_piece 0x8, DW_OP_lit0, DW_OP_stack_value, DW_OP_piece 0x1"
        self.assertFalse(is_described(flag_only, 0, 9))
        both = "DW_OP_reg0 RAX, DW_OP_piece 0x8, DW_OP_lit0, DW_OP_stack_value, DW_OP_piece 0x1"
        self.assertTrue(is_described(both, 0, 9))

    def test_reads_names_and_locations_from_lldb(self):
        line = '     Variable: id = {0x1a4}, name = "p0", type = "main.Point", valid ranges = <block>, '
        line += f"location = {FIRST_HALF}, decl = seed1.swift:15\n"
        self.assertEqual(find_locations("Address: x\n" + line), {"p0": FIRST_HALF})

    def test_known_problems(self):
        less = "[0x1, 0x2) -> DW_OP_breg14 R14+0, DW_OP_breg3 RBX+0, DW_OP_lt, DW_OP_stack_value"
        self.assertEqual(known_problem(less, 0, 1), "comparison")
        self.assertEqual(known_problem(FIRST_HALF, 8, 8), "undescribed")
        self.assertIsNone(known_problem("[0x1, 0x2) -> DW_OP_left", 0, 8))

    def test_finds_fixed_numbers(self):
        for fixed in [
            "<decoding error> 00 00 00 00 00 00 f8 7f",
            "[0x1, 0x2) -> DW_OP_implicit_value 0x8 0x00 0x00 0x00 0x00 0x00 0x00 0xf8 0x7f",
            "[0x1, 0x2) -> DW_OP_lit0, DW_OP_stack_value",
            "DW_OP_consts -5, DW_OP_stack_value",
        ]:
            self.assertTrue(is_constant(fixed), fixed)
        self.assertEqual(known_problem("DW_OP_lit3, DW_OP_stack_value", 0, 8), "constant")
        for place in [FIRST_HALF, "DW_OP_breg5 RDI+0, DW_OP_lit5, DW_OP_mod, DW_OP_stack_value", ""]:
            self.assertFalse(is_constant(place), place)


if __name__ == "__main__":
    unittest.main()
