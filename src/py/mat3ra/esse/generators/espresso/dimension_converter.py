from .definition_command import DefinitionCommand
from .element_converter import ElementConverter
from .property_schema_builder import PropertySchemaBuilder
from .schema_fragment import SchemaFragment


class DimensionConverter(ElementConverter):
    """
    `dimension name -start 1 -end N -type TYPE { ... }`: an array property, `name(i)` in Fortran.
    A numeric `-end` fixes the length; a symbolic one (`ntyp`) leaves it open.
    """

    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        builder = PropertySchemaBuilder(command.options["type"], [command])
        schema: dict = {"type": "array", "items": builder.build_scalar_schema()}
        length = fixed_length(command.options.get("start", "1"), command.options.get("end", ""))
        if length is not None:
            schema["minItems"] = length
            schema["maxItems"] = length
        description = builder.description()
        if description:
            schema["description"] = description
        return SchemaFragment(properties={command.identifier: schema})


def fixed_length(start: str, end: str):
    if start.strip().isdigit() and end.strip().isdigit():
        return int(end) - int(start) + 1
    return None
