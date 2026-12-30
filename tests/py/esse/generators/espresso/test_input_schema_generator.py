import os
import unittest

import jsonschema
from mat3ra.esse.generators.espresso.definition_parser import parse_definition
from mat3ra.esse.generators.espresso.input_schema_generator import InputSchemaGenerator

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_input.def")


class TestInputSchemaGenerator(unittest.TestCase):
    def setUp(self):
        with open(FIXTURE_PATH, encoding="utf-8") as fixture:
            self.input_description = parse_definition(fixture.read())[0]
        overrides = {"system": {"properties": {"nbnd": {"default": 8}, "removed_upstream": {"default": 1}}}}
        self.schemas = InputSchemaGenerator("1.0", overrides).generate(self.input_description)
        self.schema = self.schemas["system"]
        self.properties = self.schema["properties"]

    def test_generates_one_valid_schema_per_namelist(self):
        self.assertEqual(list(self.schemas), ["system"])
        self.assertEqual(self.schema["$id"], "apse/file/applications/espresso/1.0/sample.x/system")
        jsonschema.Draft7Validator.check_schema(self.schema)

    def test_variable_with_options(self):
        self.assertEqual(self.properties["occupations"]["enum"], ["smearing", "smear", "fixed"])
        self.assertEqual(self.properties["occupations"]["default"], "fixed")
        self.assertIn("'smearing', 'smear': metallic smearing. 'fixed'.", self.properties["occupations"]["description"])
        self.assertEqual(
            self.properties["vdw_version"], {**self.properties["vdw_version"], "enum": [2, 3], "default": 3}
        )

    def test_literal_defaults_and_described_ones(self):
        self.assertEqual(self.properties["lspinorb"], {"type": "boolean", "default": False})
        self.assertEqual(self.properties["gate_charge"]["default"], 0)
        self.assertNotIn("default", self.properties["nstep"])
        self.assertEqual(self.properties["nstep"]["description"], "Default: 1 if calculation == 'scf'; 50 otherwise")
        self.assertEqual(
            self.properties["nbnd"]["description"],
            "number of bands (Kohn-Sham states). Default: depends on the number of electrons",
        )

    def test_only_unconditionally_required_variables_are_required(self):
        self.assertEqual(self.schema["required"], ["ibrav"])

    def test_dimensions_vargroups_and_multidimensions(self):
        self.assertEqual(self.properties["starting_charge"]["items"], {"type": "number", "default": 0})
        self.assertNotIn("maxItems", self.properties["starting_charge"])
        self.assertEqual((self.properties["celldm"]["minItems"], self.properties["celldm"]["maxItems"]), (6, 6))
        self.assertEqual(self.properties["B"]["default"], 1)
        self.assertEqual(self.properties["A"]["description"], "Lattice parameters in ANGSTROM.")
        row = self.properties["Hubbard_occ"]["items"]
        self.assertEqual(row["items"][1], {"type": "integer", "minimum": 1, "maximum": 3})
        self.assertEqual((row["minItems"], row["maxItems"]), (3, 3))

    def test_either_or_group_allows_one_alternative(self):
        validator = jsonschema.Draft7Validator(self.schema)
        self.assertTrue(validator.is_valid({"ibrav": 0, "celldm": [1, 0, 0, 0, 0, 0]}))
        self.assertTrue(validator.is_valid({"ibrav": 0, "A": 1.0, "B": 2.0}))
        self.assertFalse(validator.is_valid({"ibrav": 0, "celldm": [1, 0, 0, 0, 0, 0], "A": 1.0}))

    def test_overrides_are_applied(self):
        self.assertEqual(self.properties["nbnd"]["default"], 8)

    def test_override_of_a_property_not_generated_is_ignored(self):
        with self.assertLogs("mat3ra.esse.generators.espresso", level="WARNING"):
            schemas = InputSchemaGenerator("1.0", {"system": {"properties": {"removed_upstream": {}}}}).generate(
                self.input_description
            )
        self.assertNotIn("removed_upstream", schemas["system"]["properties"])
        self.assertNotIn("removed_upstream", self.properties)
