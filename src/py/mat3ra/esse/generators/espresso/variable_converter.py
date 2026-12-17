from .definition_command import DefinitionCommand
from .documentation_text import clean_documentation_text
from .element_converter import ElementConverter
from .property_schema_builder import PropertySchemaBuilder
from .schema_fragment import SchemaFragment

REQUIRED_STATUS = "REQUIRED"


class VariableConverter(ElementConverter):
    """
    `var name -type TYPE { ... }`: one scalar property.
    """

    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        builder = PropertySchemaBuilder(command.options["type"], [command])
        fragment = SchemaFragment(properties={command.identifier: with_description(builder)})
        if is_required(command):
            fragment.required.append(command.identifier)
        return fragment


def with_description(builder: PropertySchemaBuilder) -> dict:
    schema = builder.build_scalar_schema()
    description = builder.description()
    if description:
        schema["description"] = description
    return schema


def is_required(command: DefinitionCommand) -> bool:
    statuses = command.children_named("status")
    return any(clean_documentation_text(status.body or "").upper() == REQUIRED_STATUS for status in statuses)
