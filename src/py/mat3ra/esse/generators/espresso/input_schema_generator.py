import logging

from .card_schema_builder import CardSchemaBuilder
from .definition_command import DefinitionCommand
from .main_schema_builder import MainSchemaBuilder
from .merge_patch import apply_merge_patch
from .namelist_schema_builder import NamelistSchemaBuilder

SCHEMA_ID_TEMPLATE = "apse/file/applications/espresso/{version}/{program}"
# Cards of the definition file that ESSE has schemas for; the others are left out for now.
GENERATED_CARDS = ("ATOMIC_SPECIES", "ATOMIC_POSITIONS", "K_POINTS", "CELL_PARAMETERS", "HUBBARD")
LOGGER = logging.getLogger(__name__)


class InputSchemaGenerator:
    """
    Generates the ESSE schemas of one program's input (e.g. pw.x) from its parsed helpdoc
    definition: one schema per namelist and per card in `GENERATED_CARDS`, with the
    hand-maintained overrides for that file applied last, and the main schema that refers to them.
    """

    def __init__(self, version: str, overrides: dict[str, dict]):
        self.version_ = version
        self.overrides_ = overrides
        self.namelist_schema_builder_ = NamelistSchemaBuilder()
        self.card_schema_builder_ = CardSchemaBuilder()
        self.main_schema_builder_ = MainSchemaBuilder()

    def generate(self, input_description: DefinitionCommand) -> dict[str, dict]:
        """
        The namelist and card schemas, keyed by file name (`system` for `&SYSTEM`).
        """
        main_schema_id = self.main_schema_id(input_description)
        schemas = {}
        for block in find_blocks(input_description):
            file_name = block.identifier.lower()
            schema_builder = self.card_schema_builder_ if block.name == "card" else self.namelist_schema_builder_
            schema = schema_builder.build(block, f"{main_schema_id}/{file_name.replace('_', '-')}")
            patch = patch_of_existing_properties(schema, self.overrides_.get(file_name, {}))
            schemas[file_name] = apply_merge_patch(schema, patch)
        return schemas

    def generate_main_schema(self, input_description: DefinitionCommand) -> dict:
        schema_id = self.main_schema_id(input_description)
        return self.main_schema_builder_.build(input_description, schema_id, find_blocks(input_description))

    def main_schema_id(self, input_description: DefinitionCommand) -> str:
        return SCHEMA_ID_TEMPLATE.format(version=self.version_, program=input_description.options["program"])


def find_blocks(input_description: DefinitionCommand) -> list[DefinitionCommand]:
    cards = [card for card in input_description.children_named("card") if card.identifier in GENERATED_CARDS]
    return input_description.children_named("namelist") + cards


def patch_of_existing_properties(schema: dict, patch: dict) -> dict:
    """
    The override `patch` without entries for properties that `schema` lacks: a merge patch would
    otherwise add them, and a key removed upstream would come back through a stale override.
    """
    properties_patch = patch.get("properties") or {}
    stale_names = [name for name in properties_patch if name not in schema["properties"]]
    for name in stale_names:
        LOGGER.warning("Override for %s in %s ignored: the property is not generated", name, schema["$id"])
    if not stale_names:
        return patch
    kept_properties = {name: value for name, value in properties_patch.items() if name not in stale_names}
    return {**patch, "properties": kept_properties}
