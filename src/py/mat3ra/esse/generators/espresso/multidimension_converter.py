from .definition_command import DefinitionCommand
from .element_converter import ElementConverter
from .property_schema_builder import PropertySchemaBuilder
from .schema_fragment import SchemaFragment


class MultidimensionConverter(ElementConverter):
    """
    `multidimension name -indexes i,j -start 1,1 -end ntyp,3 -type TYPE`: a sparse array
    `name(i,j)`, written as a list of rows `[i, j, value]`, each a tuple whose index items carry
    the bounds known from the definition.
    """

    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        builder = PropertySchemaBuilder(command.options["type"], [command])
        indexes = split_list(command.options.get("indexes", ""))
        row_items = index_schemas(command) + [builder.build_scalar_schema()]
        row_schema = {"type": "array", "items": row_items, "minItems": len(row_items), "maxItems": len(row_items)}
        rows_description = f"Each item is a row [{', '.join(indexes + ['value'])}]."
        description = " ".join(text for text in (builder.description(), rows_description) if text)
        schema = {"type": "array", "items": row_schema, "description": description}
        return SchemaFragment(properties={command.identifier: schema})


def index_schemas(command: DefinitionCommand) -> list[dict]:
    starts = split_list(command.options.get("start", ""))
    ends = split_list(command.options.get("end", ""))
    schemas = []
    for start, end in zip(starts, ends):
        schema: dict = {"type": "integer"}
        if start.isdigit():
            schema["minimum"] = int(start)
        if end.isdigit():
            schema["maximum"] = int(end)
        schemas.append(schema)
    return schemas


def split_list(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]
