from dataclasses import dataclass


@dataclass(frozen=True)
class TclWord:
    """
    One word of a Tcl command: its text, with the outer braces or quotes removed, and whether it
    was written in braces (a braced word is never an option name and may be a command body).
    """

    text: str
    is_braced: bool = False
