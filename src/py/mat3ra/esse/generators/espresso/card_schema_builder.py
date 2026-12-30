from .card_syntax_converter import CardSyntaxConverter
from .definition_command import DefinitionCommand
from .documentation_text import join_documentation_texts
from .namelist_schema_builder import JSON_SCHEMA_DRAFT
from .property_schema_builder import PropertySchemaBuilder

CASE_COMMANDS = ("when", "elsewhen", "otherwise")


class CardSchemaBuilder:
    """
    Builds the ESSE schema of a card: `card_option` is the option after the card name, `values`
    its contents. A card with several syntaxes (`choose { when -test "DFT+U" ... }`) accepts any
    one of them; `anyOf`, since the same rows can be valid in more than one.
    """

    def __init__(self):
        self.syntax_converter_ = CardSyntaxConverter()

    def build(self, card: DefinitionCommand, schema_id: str) -> dict:
        schema: dict = {
            "$id": schema_id,
            "$schema": JSON_SCHEMA_DRAFT,
            "title": f"{card.identifier.lower().replace('_', ' ')} schema",
        }
        description = join_documentation_texts(label.body for label in card.children_named("label"))
        if description:
            schema["description"] = description
        properties = {}
        flag = card.first_child_named("flag")
        if flag is not None:
            properties["card_option"] = card_option_schema(flag)
        properties["values"] = self.build_values(card)
        return {**schema, "type": "object", "additionalProperties": False, "properties": properties}

    def build_values(self, card: DefinitionCommand) -> dict:
        choice = card.first_child_named("choose")
        if choice is None:
            return self.build_syntax(card)
        # A case without a syntax only holds a message: the card is ignored in that case.
        cases = [case for case in choice.children if case.name in CASE_COMMANDS and case.first_child_named("syntax")]
        if len(cases) == 1:
            return self.build_syntax(cases[0])
        return {"anyOf": [{"description": describe_case(case), **self.build_syntax(case)} for case in cases]}

    def build_syntax(self, parent: DefinitionCommand) -> dict:
        syntaxes = parent.children_named("syntax")
        if len(syntaxes) != 1:
            raise ValueError(f"Expected one syntax in {parent.name} {parent.identifier}, found {len(syntaxes)}")
        return self.syntax_converter_.convert(syntaxes[0])


def card_option_schema(flag: DefinitionCommand) -> dict:
    """
    Unlike the values of a CHARACTER variable, card options are written without quotes.
    """
    return {
        "type": "string",
        "enum": card_option_names(flag),
        "description": PropertySchemaBuilder("CHARACTER", [flag]).description(),
    }


def card_option_names(flag: DefinitionCommand) -> list[str]:
    """
    The documented options or, where the options are described in prose, `enum { alat | bohr }`.
    """
    options = [option for block in flag.children_named("options") for option in block.children_named("opt")]
    names = [name.strip() for option in options for name in option.options["val"].split(",")]
    enumeration = flag.first_child_named("enum")
    if names or enumeration is None:
        return names
    return [name.strip() for name in (enumeration.body or "").split("|")]


def describe_case(case: DefinitionCommand) -> str:
    return f"IF {' '.join(case.options['test'].split())}" if "test" in case.options else "OTHERWISE"
