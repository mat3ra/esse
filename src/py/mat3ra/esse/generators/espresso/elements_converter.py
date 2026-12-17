from .definition_command import DefinitionCommand
from .element_converter import ElementConverter
from .schema_fragment import SchemaFragment


class ElementsConverter:
    """
    Converts the elements of a namelist (or of a group in it) with the converter registered for
    each element name. Elements without a converter (`label`, `info`, `see`) contribute nothing.
    """

    def __init__(self):
        self.converters_: dict[str, ElementConverter] = {}

    def register(self, element_name: str, converter: ElementConverter) -> "ElementsConverter":
        self.converters_[element_name] = converter
        return self

    def convert(self, commands: list[DefinitionCommand]) -> SchemaFragment:
        fragment = SchemaFragment()
        for command in commands:
            converter = self.converters_.get(command.name)
            if converter is not None:
                fragment.extend(converter.convert(command))
        return fragment
