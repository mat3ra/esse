import os
import unittest

import jsonschema
from mat3ra.esse.generators.espresso.card_schema_builder import CardSchemaBuilder
from mat3ra.esse.generators.espresso.definition_parser import parse_definition
from mat3ra.esse.generators.espresso.input_schema_generator import InputSchemaGenerator

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_card.def")
U_ROW = {"U": "U", "label": "Fe", "manifold": "3d", "u_val": 4.0}
V_ROW = {
    "V": "V",
    "label(I)": "Fe",
    "manifold(I)": "3d",
    "label(J)": "O",
    "manifold(J)": "2p",
    "I": 1,
    "J": 2,
    "v_val(I,J)": 0.5,
}


class TestCardSchemaBuilder(unittest.TestCase):
    def setUp(self):
        with open(FIXTURE_PATH, encoding="utf-8") as fixture:
            self.input_description = parse_definition(fixture.read())[0]
        self.schemas = InputSchemaGenerator("1.0", {}).generate(self.input_description)
        self.schema = self.schemas["hubbard"]
        self.cases = self.schema["properties"]["values"]["anyOf"]

    def is_valid(self, *rows) -> bool:
        return jsonschema.Draft7Validator(self.schema).is_valid({"card_option": "atomic", "values": list(rows)})

    def test_generates_only_the_selected_cards(self):
        self.assertEqual(list(self.schemas), ["hubbard"])
        self.assertEqual(self.schema["$id"], "apse/file/applications/espresso/1.0/sample.x/hubbard")
        jsonschema.Draft7Validator.check_schema(self.schema)

    def test_card_options(self):
        card_option = self.schema["properties"]["card_option"]
        self.assertEqual(card_option["enum"], ["atomic", "ortho-atomic"])
        self.assertIn("atomic: use atomic orbitals.", card_option["description"])

    def test_rows_after_etc_are_repetitions(self):
        descriptions = [case["description"] for case in self.cases]
        self.assertEqual(descriptions, ["IF DFT+U", "IF DFT+U+V", "IF orbital-resolved"])
        self.assertEqual(list(self.cases[0]["items"]["properties"]), ["U", "label", "manifold", "u_val"])
        self.assertEqual(len(self.cases[1]["items"]["oneOf"]), 2)

    def test_field_documentation(self):
        row = self.cases[0]["items"]
        self.assertEqual(row["description"], "Syntax: U {label-manifold u_val}")
        self.assertEqual(row["properties"]["label"]["description"], "label of the atom (as defined in ATOMIC_SPECIES)")
        self.assertNotIn("description", row["properties"]["manifold"])

    def test_index_that_is_a_column_stays_in_the_field_name(self):
        self.assertEqual(list(self.cases[1]["items"]["oneOf"][1]["properties"]), list(V_ROW))

    def test_second_index_makes_a_list_and_prose_values_an_enum(self):
        properties = self.cases[2]["items"]["properties"]
        self.assertEqual(properties["paramType"]["enum"], ["U", "J"])
        self.assertEqual(properties["eigenstate"]["items"], {"type": "integer"})
        self.assertEqual(properties["eigenstate"]["description"], "index of the m-th eigenstate")

    def test_rows_valid_in_several_cases_are_accepted(self):
        self.assertTrue(self.is_valid(U_ROW))
        self.assertTrue(self.is_valid(U_ROW, V_ROW))
        self.assertFalse(self.is_valid({"U": "U", "label": "Fe"}))
        self.assertFalse(self.is_valid({**U_ROW, "unknown": 1}))

    def test_types_must_match_the_variables(self):
        card = parse_definition("card BAD { syntax { line { vargroup -type {REAL, REAL} { var x } } line { etc } } }")[
            0
        ]
        with self.assertRaises(ValueError):
            CardSchemaBuilder().build(card, "bad")
