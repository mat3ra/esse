import os
import unittest

import jsonschema
from mat3ra.esse.generators.espresso.card_schema_builder import CardSchemaBuilder
from mat3ra.esse.generators.espresso.definition_parser import parse_definition
from mat3ra.esse.generators.espresso.input_schema_generator import InputSchemaGenerator

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_card_tables.def")


class TestCardTables(unittest.TestCase):
    def setUp(self):
        with open(FIXTURE_PATH, encoding="utf-8") as fixture:
            self.input_description = parse_definition(fixture.read())[0]
        self.generator = InputSchemaGenerator("1.0", {})
        self.schemas = self.generator.generate(self.input_description)

    def is_valid(self, card_name: str, values) -> bool:
        return jsonschema.Draft7Validator(self.schemas[card_name]).is_valid({"values": values})

    def test_schemas_are_valid_and_ids_are_written_with_dashes(self):
        self.assertEqual(self.schemas["k_points"]["$id"], "apse/file/applications/espresso/1.0/sample.x/k-points")
        for schema in self.schemas.values():
            jsonschema.Draft7Validator.check_schema(schema)

    def test_table_rows_are_a_list_of_objects(self):
        items = self.schemas["atomic_positions"]["properties"]["values"]["items"]
        self.assertEqual(items["required"], ["X", "x", "y"])
        self.assertEqual(items["properties"]["y"], {"type": "number", "description": "atomic positions"})
        self.assertEqual(items["properties"]["if_pos(2)"], {"type": "integer", "default": 1})
        self.assertTrue(self.is_valid("atomic_positions", [{"X": "Si", "x": 0, "y": 0.5, "if_pos(1)": 0}]))
        self.assertFalse(self.is_valid("atomic_positions", [{"x": 0, "y": 0.5}]))

    def test_table_columns_are_an_object_of_fixed_length_lists(self):
        vector = self.schemas["cell_parameters"]["properties"]["values"]["properties"]["v1"]
        self.assertEqual((vector["minItems"], vector["maxItems"]), (3, 3))
        self.assertEqual(vector["description"], "Crystal lattice vectors")
        self.assertTrue(self.is_valid("cell_parameters", {"v1": [1, 0, 0], "v2": [0, 1, 0]}))
        self.assertFalse(self.is_valid("cell_parameters", {"v1": [1, 0], "v2": [0, 1, 0]}))
        self.assertFalse(self.is_valid("cell_parameters", {"v1": [1, 0, 0]}))

    def test_card_option_from_the_enumeration_and_card_description(self):
        schema = self.schemas["cell_parameters"]
        self.assertEqual(schema["properties"]["card_option"]["enum"], ["alat", "bohr", "angstrom"])
        self.assertEqual(schema["description"], "Must be present if ibrav == 0")

    def test_cases_with_a_table_a_single_record_and_nothing(self):
        cases = self.schemas["k_points"]["properties"]["values"]["anyOf"]
        self.assertEqual([case["type"] for case in cases], ["array", "object", "null"])
        self.assertEqual([case["description"] for case in cases], ["IF tpiba OR crystal", "IF automatic", "IF gamma"])
        self.assertEqual(cases[1]["properties"]["sk1"]["description"], "offset of the grid")
        self.assertTrue(self.is_valid("k_points", [{"xk_x": 0, "wk": 1}]))
        self.assertTrue(self.is_valid("k_points", {"nk1": 2, "sk1": 0}))
        self.assertTrue(self.is_valid("k_points", None))

    def test_number_of_rows_is_left_out(self):
        cases = self.schemas["k_points"]["properties"]["values"]["anyOf"]
        self.assertEqual(list(cases[0]["items"]["properties"]), ["xk_x", "wk"])

    def test_other_values_beside_a_table_are_an_error(self):
        line = "line { var other -type REAL }"
        table = "table t { rows -start 1 -end n { col x -type REAL } }"
        card = parse_definition(f"card BAD {{ syntax {{ {line}; {table} }} }}")[0]
        with self.assertRaises(ValueError):
            CardSchemaBuilder().build(card, "bad")

    def test_main_schema_refers_to_every_block(self):
        schema = self.generator.generate_main_schema(self.input_description)
        self.assertEqual(schema["$id"], "apse/file/applications/espresso/1.0/sample.x")
        self.assertEqual(
            list(schema["properties"]), ["SYSTEM", "IONS", "ATOMIC_POSITIONS", "K_POINTS", "CELL_PARAMETERS"]
        )
        self.assertEqual(schema["properties"]["SYSTEM"], {"$ref": "./sample.x/system.json"})
        self.assertEqual(schema["properties"]["IONS"], {"oneOf": [{"$ref": "./sample.x/ions.json"}, {"type": "null"}]})
