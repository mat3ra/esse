import re

from .documentation_text import clean_documentation_text, join_documentation_texts

FIELDS_HEADING_PATTERN = re.compile(r"@b\s+Where:")
FIELD_PATTERN = re.compile(r"^\s*@[bi]\s+(?P<name>\S+)\s*=\s*(?P<text>.*)$")
ALLOWED_VALUES_PATTERN = re.compile(r"allowed values:(?P<values>.*)", re.DOTALL)
BOLD_WORD_PATTERN = re.compile(r"@b\s+(\w+)")


class CardRowDocumentation:
    """
    The `info` texts of a card row. The part before the `Where:` heading describes the row; the
    `name = text` entries after it describe its fields; examples are left out.
    """

    def __init__(self, texts: list[str]):
        self.field_texts_: dict[str, str] = {}
        row_texts = []
        for text in texts:
            row_text, *field_sections = FIELDS_HEADING_PATTERN.split(text, maxsplit=1)
            row_texts.append(row_text)
            for section in field_sections:
                self.field_texts_.update(parse_field_texts(section))
        self.row_description = join_documentation_texts(row_texts)

    def field_description(self, name: str) -> str:
        return clean_documentation_text(self.field_texts_.get(name, ""))

    def field_values(self, name: str) -> list[str]:
        """
        Values listed in prose: `allowed values: @b U, @b J and either @b B ...`.
        """
        match = ALLOWED_VALUES_PATTERN.search(self.field_texts_.get(name, ""))
        return BOLD_WORD_PATTERN.findall(match["values"]) if match else []


def parse_field_texts(section: str) -> dict[str, str]:
    """
    Entries start with a marked-up `name =` and may continue on the next lines, up to a blank one.
    """
    texts: dict[str, str] = {}
    current_name = None
    for line in section.splitlines():
        match = FIELD_PATTERN.match(line)
        if match:
            current_name = match["name"]
            texts[current_name] = match["text"]
        elif not line.strip():
            current_name = None
        elif current_name is not None:
            texts[current_name] += f"\n{line}"
    return texts
