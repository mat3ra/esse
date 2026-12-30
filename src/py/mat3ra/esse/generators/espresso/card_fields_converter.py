from .definition_command import DefinitionCommand
from .property_schema_builder import PropertySchemaBuilder
from .schema_fragment import SchemaFragment
from .variable_converter import with_description

FIELD_COMMANDS = ("col", "row", "var")
FIELD_GROUP_COMMANDS = ("colgroup", "rowgroup", "vargroup")
OPTIONAL_COMMAND = "optional"


class CardFieldsConverter:
    """
    Converts individually documented card values, i.e. the columns or rows of a `table` or the
    variables of a `line`, into properties. Members of a group share its type and documentation.
    Every field is required unless it is wrapped in `optional`.
    """

    def convert(self, parent: DefinitionCommand) -> SchemaFragment:
        fragment = SchemaFragment()
        for child in parent.children:
            if child.name == OPTIONAL_COMMAND:
                fragment.properties.update(self.convert(child).properties)
            elif child.name in FIELD_GROUP_COMMANDS:
                fragment.extend(convert_fields(child.children, [child]))
            elif child.name in FIELD_COMMANDS:
                fragment.extend(convert_fields([child], []))
        return fragment


def convert_fields(commands: list[DefinitionCommand], groups: list[DefinitionCommand]) -> SchemaFragment:
    fragment = SchemaFragment()
    for field in commands:
        if field.name not in FIELD_COMMANDS:
            continue
        documenting_commands = [field, *groups]
        fortran_type = next(command.options["type"] for command in documenting_commands if "type" in command.options)
        fragment.properties[field.identifier] = with_description(
            PropertySchemaBuilder(fortran_type, documenting_commands)
        )
        fragment.required.append(field.identifier)
    return fragment


def object_schema(fragment: SchemaFragment) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": fragment.properties,
        "required": fragment.required,
    }
