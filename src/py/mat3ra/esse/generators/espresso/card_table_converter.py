from .card_fields_converter import CardFieldsConverter, object_schema
from .definition_command import DefinitionCommand


class CardTableConverter:
    """
    Converts a `table` of a card. A table with `rows` (`rows -start 1 -end nat { col X ... }`) is
    a list of objects with one field per column. A table with `cols`, whose named items run along
    the lines (`cols -start 1 -end 3 { row v1 ... }`), is an object of fixed-length lists.
    """

    def __init__(self):
        self.fields_converter_ = CardFieldsConverter()

    def convert(self, table: DefinitionCommand) -> dict:
        rows = table.first_child_named("rows")
        if rows is not None:
            return {"type": "array", "items": object_schema(self.fields_converter_.convert(rows))}
        columns = table.first_child_named("cols")
        if columns is None:
            raise ValueError(f"Table {table.identifier} has neither rows nor cols")
        return self.convert_columns(columns)

    def convert_columns(self, columns: DefinitionCommand) -> dict:
        length = int(columns.options["end"]) - int(columns.options["start"]) + 1
        fragment = self.fields_converter_.convert(columns)
        fragment.properties = {name: list_schema(schema, length) for name, schema in fragment.properties.items()}
        return object_schema(fragment)


def row_count_variable(table: DefinitionCommand) -> str | None:
    """
    `nks` for `rows -start 1 -end nks`.
    """
    rows = table.first_child_named("rows")
    return None if rows is None else rows.options.get("end")


def list_schema(item_schema: dict, length: int) -> dict:
    items = {name: value for name, value in item_schema.items() if name != "description"}
    schema = {"type": "array", "items": items, "minItems": length, "maxItems": length}
    if "description" in item_schema:
        schema["description"] = item_schema["description"]
    return schema
