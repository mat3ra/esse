from .definition_command import DefinitionCommand
from .element_converter import ElementConverter
from .elements_converter import ElementsConverter
from .schema_fragment import SchemaFragment


class GroupConverter(ElementConverter):
    """
    `group { label {...} elements... }`. A group with one label only documents its elements. A
    group split by several labels ("Either: ... Or: ...") lists alternatives of which at most one
    may be used; the properties of every alternative are kept, and the exclusion is recorded.
    """

    def __init__(self, elements_converter: ElementsConverter):
        self.elements_converter_ = elements_converter

    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        segments = split_by_labels(command.children)
        fragment = self.elements_converter_.convert(command.children)
        if len(segments) > 1:
            alternatives = [list(self.elements_converter_.convert(segment).properties) for segment in segments]
            fragment.exclusive_alternatives.append(alternatives)
        return fragment


def split_by_labels(commands: list[DefinitionCommand]) -> list[list[DefinitionCommand]]:
    segments: list[list[DefinitionCommand]] = []
    for command in commands:
        if command.name == "label":
            segments.append([])
        elif segments:
            segments[-1].append(command)
    return [segment for segment in segments if segment]
