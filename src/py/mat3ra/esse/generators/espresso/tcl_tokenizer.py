from .tcl_word import TclWord

COMMAND_SEPARATORS = "\n;"
WORD_SEPARATORS = " \t\r"


class TclTokenizer:
    """
    Splits the Tcl-like text of a helpdoc definition file into commands, each a list of words.
    Only the subset of Tcl used by helpdoc is supported: braced words (nested, kept verbatim),
    double-quoted words, bare words with backslash escapes, comments and line continuations.
    """

    def __init__(self, text: str):
        self.text_ = text
        self.position_ = 0

    def commands(self) -> list[list[TclWord]]:
        commands: list[list[TclWord]] = []
        words: list[TclWord] = []
        while self.position_ < len(self.text_):
            character = self.text_[self.position_]
            if character in COMMAND_SEPARATORS:
                self.position_ += 1
                words = self.close_command(commands, words)
            elif character in WORD_SEPARATORS or self.is_line_continuation():
                self.position_ += 2 if character == "\\" else 1
            elif character == "#" and not words:
                self.skip_to_end_of_line()
            else:
                words.append(self.read_word())
        self.close_command(commands, words)
        return commands

    @staticmethod
    def close_command(commands: list[list[TclWord]], words: list[TclWord]) -> list[TclWord]:
        if words:
            commands.append(words)
        return []

    def is_line_continuation(self) -> bool:
        return self.text_.startswith("\\\n", self.position_)

    def skip_to_end_of_line(self) -> None:
        end_of_line = self.text_.find("\n", self.position_)
        self.position_ = len(self.text_) if end_of_line == -1 else end_of_line

    def read_word(self) -> TclWord:
        character = self.text_[self.position_]
        if character == "{":
            return TclWord(self.read_braced_text(), is_braced=True)
        if character == '"':
            return TclWord(self.read_quoted_text())
        return TclWord(self.read_bare_text())

    def read_braced_text(self) -> str:
        depth = 0
        start = self.position_ + 1
        while self.position_ < len(self.text_):
            character = self.text_[self.position_]
            if character == "\\":
                self.position_ += 2
                continue
            depth += {"{": 1, "}": -1}.get(character, 0)
            self.position_ += 1
            if depth == 0:
                return self.text_[start : self.position_ - 1]
        raise ValueError(f"Unbalanced braces in word starting at offset {start - 1}")

    def read_quoted_text(self) -> str:
        start = self.position_ + 1
        self.position_ = start
        while self.position_ < len(self.text_) and self.text_[self.position_] != '"':
            self.position_ += 2 if self.text_[self.position_] == "\\" else 1
        if self.position_ >= len(self.text_):
            raise ValueError(f"Unterminated quoted word starting at offset {start - 1}")
        self.position_ += 1
        return self.text_[start : self.position_ - 1]

    def read_bare_text(self) -> str:
        characters: list[str] = []
        while self.position_ < len(self.text_):
            character = self.text_[self.position_]
            if character in WORD_SEPARATORS or character in COMMAND_SEPARATORS:
                break
            if character == "\\" and self.position_ + 1 < len(self.text_):
                self.position_ += 1
                character = self.text_[self.position_]
            characters.append(character)
            self.position_ += 1
        return "".join(characters)
