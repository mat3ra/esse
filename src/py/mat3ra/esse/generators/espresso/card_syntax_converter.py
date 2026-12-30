from .card_fields_converter import CardFieldsConverter, object_schema
from .card_row_converter import CardRowConverter
from .card_table_converter import CardTableConverter, row_count_variable
from .definition_command import DefinitionCommand
from .schema_fragment import SchemaFragment

REPETITION_COMMAND = "etc"


class CardSyntaxConverter:
    """
    Converts one `syntax` of a card into the schema of the card's `values`:
    - a `table`: see `CardTableConverter`;
    - lines with `line { etc }` among them: a list of rows, one kind per line before `etc`;
    - other lines: a single object with the values of all of them (the `automatic` k-point grid);
    - nothing (`gamma` k-points): null.
    """

    def __init__(self):
        self.row_converter_ = CardRowConverter()
        self.fields_converter_ = CardFieldsConverter()
        self.table_converter_ = CardTableConverter()

    def convert(self, syntax: DefinitionCommand) -> dict:
        table = syntax.first_child_named("table")
        lines = syntax.children_named("line")
        if table is not None:
            check_lines_only_count_rows(self.convert_lines(lines), table)
            return self.table_converter_.convert(table)
        if not lines:
            return {"type": "null"}
        if any(is_repetition(line) for line in lines):
            return self.convert_repeated_rows(lines)
        return object_schema(self.convert_lines(lines))

    def convert_lines(self, lines: list[DefinitionCommand]) -> SchemaFragment:
        fragment = SchemaFragment()
        for line in lines:
            fragment.extend(self.fields_converter_.convert(line))
        return fragment

    def convert_repeated_rows(self, lines: list[DefinitionCommand]) -> dict:
        rows = [self.row_converter_.convert(row) for row in find_rows(lines)]
        return {"type": "array", "items": rows[0] if len(rows) == 1 else {"oneOf": rows}}


def is_repetition(line: DefinitionCommand) -> bool:
    return line.first_child_named(REPETITION_COMMAND) is not None


def check_lines_only_count_rows(fragment: SchemaFragment, table: DefinitionCommand) -> None:
    """
    A line before a table may hold its number of rows (`nks`). It is left out of the schema, being
    the length of the list; any other value would be lost, so it is an error.
    """
    unexpected_names = [name for name in fragment.properties if name != row_count_variable(table)]
    if unexpected_names:
        raise ValueError(f"Values {unexpected_names} beside table {table.identifier} are not supported")


def find_rows(lines: list[DefinitionCommand]) -> list[DefinitionCommand]:
    """
    The rows up to `line { etc }`; the lines after it repeat them for the last atom. A row that may
    be left out is wrapped in `conditional`.
    """
    rows = []
    for line in lines:
        if is_repetition(line):
            break
        for container in [line, *line.children_named("conditional")]:
            rows.extend(container.children_named("vargroup"))
    if not rows:
        raise ValueError("No rows of named values found before `line { etc }`")
    return rows
