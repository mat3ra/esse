"""
Generate the ESSE schemas of a Quantum ESPRESSO program's input from its helpdoc definition file.

Example, from the repository root:
    python -m mat3ra.esse.generators.espresso --tag qe-7.2 --version 7.2
"""

import argparse
import json
import logging
import os

from .definition_parser import parse_definition
from .definition_source import read_definition_text
from .input_schema_generator import InputSchemaGenerator

LOGGER = logging.getLogger("mat3ra.esse.generators.espresso")
LOG_LEVELS = ["critical", "error", "warning", "info", "debug"]
OVERRIDES_PATH_TEMPLATE = "manifest/espresso/{version}/{program}/overrides.json"


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", required=True, help="Quantum ESPRESSO release tag, e.g. qe-7.2")
    parser.add_argument("--version", required=True, help="version directory in ESSE, e.g. 7.2")
    parser.add_argument("--definition", default="PW/Doc/INPUT_PW.def", help="definition file in the QE repository")
    parser.add_argument("--overrides", help=f"merge patches per file, default: {OVERRIDES_PATH_TEMPLATE}")
    parser.add_argument("--output", default="schema/apse/file/applications/espresso")
    parser.add_argument("--cache", default=".cache/espresso", help="where downloaded definition files are kept")
    parser.add_argument(
        "--namelists",
        help="comma-separated file names to write, e.g. control,k_points; default: all of them and the main schema",
    )
    parser.add_argument("--log-level", default="error", choices=LOG_LEVELS)
    return parser.parse_args()


def read_overrides(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as overrides_file:
        return json.load(overrides_file)


def write_schema(schema: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as schema_file:
        schema_file.write(json.dumps(schema, indent=4, ensure_ascii=False) + "\n")
    LOGGER.info("Wrote %s", path)


def main() -> None:
    arguments = parse_arguments()
    logging.basicConfig(level=arguments.log_level.upper())
    definition_text = read_definition_text(arguments.tag, arguments.definition, arguments.cache)
    input_description = parse_definition(definition_text)[0]
    program = input_description.options["program"]
    overrides_path = arguments.overrides or OVERRIDES_PATH_TEMPLATE.format(version=arguments.version, program=program)
    generator = InputSchemaGenerator(arguments.version, read_overrides(overrides_path))
    selected_names = arguments.namelists.split(",") if arguments.namelists else None
    version_directory = os.path.join(arguments.output, arguments.version)
    for file_name, schema in generator.generate(input_description).items():
        if selected_names is None or file_name in selected_names:
            write_schema(schema, os.path.join(version_directory, program, f"{file_name}.json"))
    if selected_names is None:
        write_schema(generator.generate_main_schema(input_description), f"{version_directory}/{program}.json")


if __name__ == "__main__":
    main()
