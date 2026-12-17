"""
Turns the text of a helpdoc definition file into a tree of `DefinitionCommand`.
"""

from .definition_command import DefinitionCommand
from .tcl_tokenizer import TclTokenizer
from .tcl_word import TclWord

# Commands whose body is documentation text, not more commands.
TEXT_BODY_COMMANDS = {
    "case",
    "default",
    "dimensionality",
    "enum",
    "info",
    "intro",
    "label",
    "message",
    "opt",
    "see",
    "status",
    "toc",
    "units",
}
# A text-body command given one of these options holds more commands instead (newer helpdoc files
# write `default -kind conditional { case -test {...} { 1 } case { 50 } }`).
STRUCTURED_BODY_OPTION_VALUES = {"kind": "conditional"}


def parse_definition(text: str) -> list[DefinitionCommand]:
    return [build_command(words) for words in TclTokenizer(text).commands()]


def build_command(words: list[TclWord]) -> DefinitionCommand:
    command = DefinitionCommand(name=words[0].text)
    index = 1
    while index < len(words):
        word = words[index]
        if is_option_name(word) and index + 1 < len(words):
            command.options[word.text[1:]] = words[index + 1].text
            index += 2
            continue
        if word.is_braced and index == len(words) - 1:
            command.body = word.text
        else:
            command.arguments.append(word.text)
        index += 1
    if command.body is not None and has_structured_body(command):
        command.children = parse_definition(command.body)
    return command


def has_structured_body(command: DefinitionCommand) -> bool:
    if command.name not in TEXT_BODY_COMMANDS:
        return True
    return any(command.options.get(name) == value for name, value in STRUCTURED_BODY_OPTION_VALUES.items())


def is_option_name(word: TclWord) -> bool:
    return not word.is_braced and word.text.startswith("-") and len(word.text) > 1
