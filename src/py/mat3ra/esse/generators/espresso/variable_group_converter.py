from .definition_command import DefinitionCommand
from .element_converter import ElementConverter
from .property_schema_builder import PropertySchemaBuilder
from .schema_fragment import SchemaFragment
from .variable_converter import with_description


class VariableGroupConverter(ElementConverter):
    """
    `vargroup -type TYPE { var A  var B ... info { ... } }`: several scalar properties of one type
    sharing their documentation. Members may carry their own `default`.
    """

    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        fragment = SchemaFragment()
        for member in command.children_named("var"):
            builder = PropertySchemaBuilder(command.options["type"], [member, command])
            fragment.properties[member.identifier] = with_description(builder)
        return fragment
