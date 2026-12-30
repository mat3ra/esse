import re

from .definition_command import DefinitionCommand
from .namelist_schema_builder import JSON_SCHEMA_DRAFT

OPTIONAL_NAMELIST_PATTERN = re.compile(r"\[\s*@b\s+&(\w+)")


class MainSchemaBuilder:
    """
    Builds the schema of a program's whole input, which refers to the schemas of its namelists and
    cards. A namelist that the introduction of the definition shows in brackets (`[ @b &IONS ... ]`)
    is only read in some calculations, so it may be null.
    """

    def build(self, input_description: DefinitionCommand, schema_id: str, blocks: list[DefinitionCommand]) -> dict:
        program = input_description.options["program"]
        introductions = [introduction.body or "" for introduction in input_description.children_named("intro")]
        optional_names = OPTIONAL_NAMELIST_PATTERN.findall("\n".join(introductions))
        return {
            "$id": schema_id,
            "$schema": JSON_SCHEMA_DRAFT,
            "title": f"{program.replace('.', '')} main schema",
            "additionalProperties": False,
            "type": "object",
            "properties": {
                block.identifier: block_schema(block, program, block.identifier in optional_names) for block in blocks
            },
        }


def block_schema(block: DefinitionCommand, program: str, is_optional: bool) -> dict:
    reference = {"$ref": f"./{program}/{block.identifier.lower()}.json"}
    return {"oneOf": [reference, {"type": "null"}]} if is_optional else reference
