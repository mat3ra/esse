from itertools import combinations

from .definition_command import DefinitionCommand
from .dimension_converter import DimensionConverter
from .elements_converter import ElementsConverter
from .group_converter import GroupConverter
from .multidimension_converter import MultidimensionConverter
from .schema_fragment import SchemaFragment
from .variable_converter import VariableConverter
from .variable_group_converter import VariableGroupConverter

JSON_SCHEMA_DRAFT = "http://json-schema.org/draft-07/schema#"


class NamelistSchemaBuilder:
    """
    Builds the ESSE schema of one Fortran namelist (`namelist SYSTEM { ... }`).
    """

    def __init__(self):
        self.elements_converter_ = create_elements_converter()

    def build(self, namelist: DefinitionCommand, schema_id: str) -> dict:
        fragment = self.elements_converter_.convert(namelist.children)
        schema: dict = {
            "$id": schema_id,
            "$schema": JSON_SCHEMA_DRAFT,
            "title": f"{namelist.identifier.lower()} schema",
            "type": "object",
            "additionalProperties": False,
            "properties": fragment.properties,
        }
        if fragment.required:
            schema["required"] = fragment.required
        schema.update(exclusion_constraints(fragment))
        return schema


def create_elements_converter() -> ElementsConverter:
    elements_converter = ElementsConverter()
    elements_converter.register("var", VariableConverter())
    elements_converter.register("vargroup", VariableGroupConverter())
    elements_converter.register("dimension", DimensionConverter())
    elements_converter.register("multidimension", MultidimensionConverter())
    elements_converter.register("group", GroupConverter(elements_converter))
    return elements_converter


def exclusion_constraints(fragment: SchemaFragment) -> dict:
    """
    "At most one of these alternatives", as draft-07 `dependencies` (ESSE schemas keep no `allOf`
    after build): for every pair of alternatives, each key of the first forbids every key of the
    second, e.g. `celldm` forbids `A`, `B`, `C`, `cosAB`, `cosAC`, `cosBC`.
    """
    dependencies: dict = {}
    for alternatives in fragment.exclusive_alternatives:
        for first, second in combinations(alternatives, 2):
            for name in first:
                forbidden = dependencies.setdefault(name, {"not": {"anyOf": []}})["not"]["anyOf"]
                forbidden.extend({"required": [other]} for other in second)
    return {"dependencies": dependencies} if dependencies else {}
