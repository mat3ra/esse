import unittest

from mat3ra.esse.generators.espresso.fortran_value import (
    parse_default_literal,
    parse_fortran_literal,
    parse_option_values,
    to_json_type,
)


class TestFortranValue(unittest.TestCase):
    def test_maps_fortran_types_case_insensitively(self):
        self.assertEqual(
            [to_json_type(name) for name in ["REAL", "integer", "LOGICAL"]], ["number", "integer", "boolean"]
        )

    def test_parses_literals(self):
        self.assertEqual(parse_fortran_literal("1.0D-4", "number"), 0.0001)
        self.assertEqual(parse_fortran_literal("20.D0", "number"), 20)
        self.assertEqual(parse_fortran_literal(".TRUE.", "boolean"), True)
        self.assertEqual(parse_fortran_literal(" 'scf' ", "string"), "scf")
        self.assertEqual(parse_fortran_literal("' '", "string"), "")
        self.assertEqual(parse_fortran_literal("' a b '", "string"), " a b")

    def test_rejects_text_that_is_not_a_literal(self):
        for text, json_type in [("50 for the other cases", "integer"), ("2.5", "integer"), ("from_scratch", "string")]:
            with self.assertRaises(ValueError):
                parse_fortran_literal(text, json_type)

    def test_default_may_carry_a_unit_or_remark(self):
        self.assertEqual(parse_default_literal("0.5D0 Kbar", "number"), 0.5)
        self.assertEqual(parse_default_literal("0.D0 for all species", "number"), 0)
        with self.assertRaises(ValueError):
            parse_default_literal("4 * ecutwfc", "number")

    def test_parses_option_synonyms_and_assignments(self):
        self.assertEqual(parse_option_values("'gaussian', 'gauss'", "string"), ["gaussian", "gauss"])
        self.assertEqual(parse_option_values("dftd3_version = 4", "integer"), [4])
