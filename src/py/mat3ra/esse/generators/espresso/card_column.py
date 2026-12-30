import re
from dataclasses import dataclass

COLUMN_PATTERN = re.compile(r"(?P<base_name>\w+)(?:\((?P<indexes>[^)]*)\))?")


@dataclass
class CardColumn:
    """
    One value of a card row, e.g. `u_val(1)`: its base name (`u_val`), its indexes (`["1"]`) and
    its Fortran type.
    """

    base_name: str
    indexes: list[str]
    fortran_type: str

    @property
    def indexed_name(self) -> str:
        return f"{self.base_name}({','.join(self.indexes)})" if self.indexes else self.base_name


def parse_columns(variable_name: str, fortran_type: str) -> list[CardColumn]:
    """
    The columns written as one `var`: `label(1)-manifold(1)` is two values joined by a dash.
    """
    return [
        CardColumn(match["base_name"], split_indexes(match["indexes"]), fortran_type)
        for match in COLUMN_PATTERN.finditer(variable_name)
    ]


def split_indexes(text: str | None) -> list[str]:
    return [index.strip() for index in text.split(",")] if text else []
