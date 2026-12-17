from abc import ABC, abstractmethod

from .definition_command import DefinitionCommand
from .schema_fragment import SchemaFragment


class ElementConverter(ABC):
    """
    Converts one helpdoc element of a namelist (`var`, `dimension`, `group`, ...) into the
    schema fragment it contributes.
    """

    @abstractmethod
    def convert(self, command: DefinitionCommand) -> SchemaFragment:
        """
        Return the fragment that `command` contributes to its namelist schema.
        """
