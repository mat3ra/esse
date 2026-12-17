import os
import unittest

from mat3ra.esse.generators.espresso.definition_parser import parse_definition

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_input.def")


class TestDefinitionParser(unittest.TestCase):
    def setUp(self):
        with open(FIXTURE_PATH, encoding="utf-8") as fixture:
            self.input_description = parse_definition(fixture.read())[0]

    def test_reads_options_of_root_command(self):
        self.assertEqual(self.input_description.options["program"], "sample.x")

    def test_separates_arguments_options_and_body(self):
        namelist = self.input_description.first_child_named("namelist")
        ibrav = namelist.first_child_named("var")
        self.assertEqual((ibrav.identifier, ibrav.options), ("ibrav", {"type": "INTEGER"}))
        self.assertEqual([child.name for child in ibrav.children], ["status", "info"])

    def test_keeps_documentation_bodies_as_text(self):
        ibrav = self.input_description.first_child_named("namelist").first_child_named("var")
        info = ibrav.first_child_named("info")
        self.assertEqual(info.children, [])
        self.assertIn("@ref celldm", info.body)

    def test_braced_option_value_is_not_the_body(self):
        occupations = self.input_description.first_child_named("namelist").children[2]
        option = occupations.first_child_named("options").children_named("opt")[0]
        self.assertEqual(option.options["val"], "'smearing', 'smear'")
        self.assertEqual(option.body.strip(), "metallic smearing")

    def test_parses_conditional_default_into_cases(self):
        nstep = self.input_description.first_child_named("namelist").children[5]
        cases = nstep.first_child_named("default").children_named("case")
        self.assertEqual([case.options.get("test") for case in cases], ["@ref calculation == 'scf'", None])
