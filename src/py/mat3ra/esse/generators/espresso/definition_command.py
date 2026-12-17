from dataclasses import dataclass, field


@dataclass
class DefinitionCommand:
    """
    One helpdoc command, e.g. `var nstep -type INTEGER { ... }`: its name (`var`), positional
    arguments (`nstep`), options (`{"type": "INTEGER"}`) and the raw text of its body, if any.
    Children are parsed from the body on demand, so documentation bodies such as `info { ... }`
    are kept as text.
    """

    name: str
    arguments: list[str] = field(default_factory=list)
    options: dict[str, str] = field(default_factory=dict)
    body: str | None = None
    children: list["DefinitionCommand"] = field(default_factory=list)

    @property
    def identifier(self) -> str:
        return self.arguments[0] if self.arguments else ""

    def children_named(self, name: str) -> list["DefinitionCommand"]:
        return [child for child in self.children if child.name == name]

    def first_child_named(self, name: str) -> "DefinitionCommand | None":
        matches = self.children_named(name)
        return matches[0] if matches else None
