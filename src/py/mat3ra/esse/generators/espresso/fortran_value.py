"""
Converts Fortran namelist literals written in helpdoc files (`'scf'`, `.false.`, `1.0D-4`) into
JSON values. Text that is not a single literal (`50 for the other cases`) raises ValueError.
"""

import re

FORTRAN_TYPE_TO_JSON_TYPE = {
    "CHARACTER": "string",
    "INTEGER": "integer",
    "REAL": "number",
    "LOGICAL": "boolean",
}
NUMBER_PATTERN = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([dDeE][+-]?\d+)?$")
QUOTED_PATTERN = re.compile(r"^'(.*)'$|^\"(.*)\"$", re.DOTALL)
ASSIGNMENT_PREFIX_PATTERN = re.compile(r"^\s*\w+\s*=\s*")
# Older helpdoc files write a default as a literal followed by its unit or a remark
# (`0.D0 Ry`, `0.5D0 Kbar`, `0.D0 for all species`); these remarks are dropped.
DEFAULT_REMARK_PATTERN = re.compile(
    r"^(?P<literal>\S+)\s+(Ry|eV|a\.u\.|Kbar|bohr|angstrom|for all species|\[unspecified\])$", re.IGNORECASE
)
LOGICAL_VALUES = {".true.": True, ".false.": False, "true": True, "false": False}

JsonValue = str | int | float | bool


def to_json_type(fortran_type: str) -> str:
    return FORTRAN_TYPE_TO_JSON_TYPE[fortran_type.upper()]


def parse_fortran_literal(text: str, json_type: str) -> JsonValue:
    text = text.strip()
    if json_type == "boolean":
        return parse_logical(text)
    if json_type in ("integer", "number"):
        return parse_number(text, json_type)
    return parse_string(text)


def parse_default_literal(text: str, json_type: str) -> JsonValue:
    """
    A default value: a literal, possibly followed by a unit or remark (see DEFAULT_REMARK_PATTERN).
    """
    match = DEFAULT_REMARK_PATTERN.match(" ".join(text.split()))
    return parse_fortran_literal(match.group("literal") if match else text, json_type)


def parse_logical(text: str) -> bool:
    try:
        return LOGICAL_VALUES[text.lower()]
    except KeyError:
        raise ValueError(f"Not a Fortran logical literal: {text!r}")


def parse_number(text: str, json_type: str) -> int | float:
    if not NUMBER_PATTERN.match(text):
        raise ValueError(f"Not a Fortran number literal: {text!r}")
    value = float(re.sub("[dD]", "e", text))
    if json_type == "integer" and not value.is_integer():
        raise ValueError(f"Not an integer literal: {text!r}")
    return int(value) if value.is_integer() else value


def parse_string(text: str) -> str:
    """
    A quoted Fortran character literal, without its trailing blanks: Fortran pads character values
    with blanks, so they carry no meaning (`title` defaults to `' '`, which is `''`).
    """
    match = QUOTED_PATTERN.match(text)
    if not match:
        raise ValueError(f"Not a quoted Fortran string: {text!r}")
    value = match.group(1) if match.group(1) is not None else match.group(2)
    return value.rstrip(" ")


def parse_option_values(text: str, json_type: str) -> list[JsonValue]:
    """
    Values of one `opt -val ...`: a literal, a comma-separated list of synonyms
    (`{'gaussian', 'gauss'}`) or an assignment (`{dftd3_version = 2}`).
    """
    values = []
    for candidate in ASSIGNMENT_PREFIX_PATTERN.sub("", text).split(","):
        try:
            values.append(parse_fortran_literal(candidate, json_type))
        except ValueError:
            continue
    return values
