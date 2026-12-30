from .card_column import CardColumn, parse_columns
from .card_row_documentation import CardRowDocumentation
from .definition_command import DefinitionCommand
from .fortran_value import to_json_type

KEYWORD_TYPE = "CHARACTER-LITERAL"


class CardRowConverter:
    """
    Converts the `vargroup` of a card line, e.g. `U label(1)-manifold(1) u_val(1)`, into the schema
    of one row: an object with a constant field for the keyword, if any, and one field per column.
    Every field is required, which is what tells the rows of a card apart.
    """

    def convert(self, row: DefinitionCommand) -> dict:
        documentation = CardRowDocumentation([info.body or "" for info in row.children_named("info")])
        columns = read_columns(row)
        properties = {}
        for keyword in row.children_named("keyword"):
            properties[keyword.identifier] = keyword_schema(keyword.identifier, documentation)
        for column in columns:
            properties[field_name(column, columns)] = column_schema(column, columns, documentation)
        schema: dict = {
            "type": "object",
            "additionalProperties": False,
            "properties": properties,
            "required": list(properties),
        }
        if documentation.row_description:
            schema["description"] = documentation.row_description
        return schema


def read_columns(row: DefinitionCommand) -> list[CardColumn]:
    variables = row.children_named("var")
    types = [name.strip() for name in row.options["type"].split(",") if name.strip() != KEYWORD_TYPE]
    if len(types) != len(variables):
        names = [variable.identifier for variable in variables]
        raise ValueError(f"Card row {names} has {len(variables)} variables but {len(types)} types")
    return [
        column
        for variable, fortran_type in zip(variables, types)
        for column in parse_columns(variable.identifier, fortran_type)
    ]


def refers_to_columns(column: CardColumn, columns: list[CardColumn]) -> bool:
    """
    True for `label(I)` in a row that also has the columns `I` and `J`: the index tells apart
    fields of the same row. In `label(1)` it only counts the rows.
    """
    column_names = {other.base_name for other in columns if not other.indexes}
    return any(index in column_names for index in column.indexes)


def field_name(column: CardColumn, columns: list[CardColumn]) -> str:
    return column.indexed_name if refers_to_columns(column, columns) else column.base_name


def is_list(column: CardColumn, columns: list[CardColumn]) -> bool:
    """
    True for `eigenstate(1,m)`: beside the row index it has one of its own, so the row holds
    several values.
    """
    return len(column.indexes) > 1 and not refers_to_columns(column, columns)


def keyword_schema(keyword: str, documentation: CardRowDocumentation) -> dict:
    return with_field_description({"type": "string", "enum": [keyword]}, documentation, [keyword])


def column_schema(column: CardColumn, columns: list[CardColumn], documentation: CardRowDocumentation) -> dict:
    schema: dict = {"type": to_json_type(column.fortran_type)}
    values = documentation.field_values(column.base_name)
    if values:
        schema["enum"] = values
    documented_names = [column.indexed_name, column.base_name]
    if is_list(column, columns):
        schema = {"type": "array", "items": schema, "minItems": 1}
        documented_names.append(f"{column.base_name}({column.indexes[-1]})")
    return with_field_description(schema, documentation, documented_names)


def with_field_description(schema: dict, documentation: CardRowDocumentation, names: list[str]) -> dict:
    descriptions = [text for text in map(documentation.field_description, names) if text]
    return {**schema, "description": descriptions[0]} if descriptions else schema
