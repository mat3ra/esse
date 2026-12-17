from dataclasses import dataclass, field


@dataclass
class SchemaFragment:
    """
    The part of an object schema that some helpdoc elements contribute: properties, the names of
    the required ones, and groups of properties of which at most one may be used (helpdoc's
    "Either: ... Or: ..." groups, e.g. `celldm` versus `A`, `B`, `C`, `cosAB`, `cosAC`, `cosBC`).
    """

    properties: dict[str, dict] = field(default_factory=dict)
    required: list[str] = field(default_factory=list)
    exclusive_alternatives: list[list[list[str]]] = field(default_factory=list)

    def extend(self, other: "SchemaFragment") -> "SchemaFragment":
        self.properties.update(other.properties)
        self.required.extend(other.required)
        self.exclusive_alternatives.extend(other.exclusive_alternatives)
        return self
