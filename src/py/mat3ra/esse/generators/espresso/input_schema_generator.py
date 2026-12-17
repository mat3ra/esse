import logging

from .definition_command import DefinitionCommand
from .merge_patch import apply_merge_patch
from .namelist_schema_builder import NamelistSchemaBuilder

SCHEMA_ID_TEMPLATE = "apse/file/applications/espresso/{version}/{program}/{file_name}"
LOGGER = logging.getLogger(__name__)


class InputSchemaGenerator:
    """
    Generates the ESSE schemas of one program's input (e.g. pw.x) from its parsed helpdoc
    definition: one schema per namelist, keyed by file name (`system` for `&SYSTEM`), with the
    hand-maintained overrides for that file applied last.
    """

    def __init__(self, version: str, overrides: dict[str, dict]):
        self.version_ = version
        self.overrides_ = overrides
        self.namelist_schema_builder_ = NamelistSchemaBuilder()

    def generate(self, input_description: DefinitionCommand) -> dict[str, dict]:
        program = input_description.options["program"]
        schemas = {}
        for namelist in input_description.children_named("namelist"):
            file_name = namelist.identifier.lower()
            schema_id = SCHEMA_ID_TEMPLATE.format(version=self.version_, program=program, file_name=file_name)
            schema = self.namelist_schema_builder_.build(namelist, schema_id)
            patch = patch_of_existing_properties(schema, self.overrides_.get(file_name, {}))
            schemas[file_name] = apply_merge_patch(schema, patch)
        return schemas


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
