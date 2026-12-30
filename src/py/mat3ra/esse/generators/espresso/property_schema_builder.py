from .definition_command import DefinitionCommand
from .documentation_text import clean_documentation_text, join_documentation_texts
from .fortran_value import parse_default_literal, parse_option_values, to_json_type


class PropertySchemaBuilder:
    """
    Builds the schema of one scalar value (a `var`, or an element of a `dimension`) from the
    helpdoc commands that document it: the variable itself and, for a `vargroup` member, its group.
    Literal defaults become `default`; any other default is kept in the description.
    """

    def __init__(self, fortran_type: str, documenting_commands: list[DefinitionCommand]):
        self.json_type_ = to_json_type(fortran_type)
        self.documenting_commands_ = documenting_commands

    def build_scalar_schema(self) -> dict:
        schema: dict = {"type": self.json_type_}
        default_value = self.default_value()
        enum_values = self.enum_values()
        if enum_values:
            # A default is a valid value even where helpdoc does not list it (vdw_corr = 'none').
            schema["enum"] = enum_values if default_value in (None, *enum_values) else enum_values + [default_value]
        if default_value is not None:
            schema["default"] = default_value
        return schema

    def default_value(self) -> object | None:
        default_command = self.first_child_named("default")
        return None if default_command is None else self.literal_default(default_command)

    def description(self) -> str:
        texts = [child.body for child in self.children_named("info")]
        for options in self.children_named("options"):
            texts.extend(describe_options(options))
        documentation = join_documentation_texts(texts)
        default_command = self.first_child_named("default")
        if default_command is None or self.literal_default(default_command) is not None:
            return documentation
        # End the documentation as a sentence, so the default does not run on from it.
        return join_documentation_texts([as_sentence(documentation), "Default: " + describe_default(default_command)])

    def enum_values(self) -> list:
        values: list = []
        for options in self.children_named("options"):
            for option in options.children_named("opt"):
                values.extend(value for value in self.option_values(option) if value not in values)
        return values

    def option_values(self, option: DefinitionCommand) -> list:
        return parse_option_values(option.options.get("val", ""), self.json_type_)

    def literal_default(self, default_command: DefinitionCommand) -> object | None:
        if default_command.children:
            return None
        try:
            return parse_default_literal(default_command.body or "", self.json_type_)
        except ValueError:
            return None

    def children_named(self, name: str) -> list[DefinitionCommand]:
        return [child for command in self.documenting_commands_ for child in command.children_named(name)]

    def first_child_named(self, name: str) -> DefinitionCommand | None:
        matches = self.children_named(name)
        return matches[0] if matches else None


def describe_options(options: DefinitionCommand) -> list[str]:
    """
    The entries of an `options` block, in order: `info` paragraphs (which may open a new case, as
    in `ion_dynamics`) and options, each documented one as `'value', 'synonym': documentation.`.
    Consecutive undocumented options are listed together: `'scf', 'nscf', 'bands'.`.
    """
    texts: list[str] = []
    undocumented_values: list[str] = []
    for entry in options.children:
        values = clean_documentation_text(entry.options.get("val", ""))
        documentation = clean_documentation_text(entry.body or "")
        if entry.name == "opt" and not documentation:
            undocumented_values.append(values)
            continue
        flush_undocumented_values(undocumented_values, texts)
        texts.append(as_sentence(f"{values}: {documentation}" if entry.name == "opt" else documentation))
    flush_undocumented_values(undocumented_values, texts)
    return texts


def flush_undocumented_values(undocumented_values: list[str], texts: list[str]) -> None:
    if undocumented_values:
        texts.append(", ".join(undocumented_values) + ".")
        undocumented_values.clear()


def as_sentence(text: str) -> str:
    return text if not text or text[-1] in ".:;!?" else text + "."


def describe_default(default_command: DefinitionCommand) -> str:
    """
    Text of a default that is not a single literal: free text, or the cases of a conditional one.
    """
    if not default_command.children:
        return clean_documentation_text(default_command.body or "")
    cases = []
    for case in default_command.children_named("case"):
        value = clean_documentation_text(case.body or "")
        test = case.options.get("test")
        cases.append(f"{value} if {clean_documentation_text(test)}" if test else f"{value} otherwise")
    return "; ".join(cases)
