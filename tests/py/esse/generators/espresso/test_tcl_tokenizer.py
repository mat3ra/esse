import unittest

from mat3ra.esse.generators.espresso.tcl_tokenizer import TclTokenizer
from mat3ra.esse.generators.espresso.tcl_word import TclWord


def command_texts(text):
    return [[word.text for word in words] for words in TclTokenizer(text).commands()]


class TestTclTokenizer(unittest.TestCase):
    def test_splits_commands_on_newlines_and_semicolons(self):
        self.assertEqual(command_texts("var a\nvar b; var c"), [["var", "a"], ["var", "b"], ["var", "c"]])

    def test_keeps_nested_braces_verbatim(self):
        words = TclTokenizer("info { a {b} c }").commands()[0]
        self.assertEqual(words[1], TclWord(" a {b} c ", is_braced=True))

    def test_braced_word_spans_lines(self):
        self.assertEqual(command_texts("info {\n line one\n}\nnext"), [["info", "\n line one\n"], ["next"]])

    def test_reads_quoted_word(self):
        self.assertEqual(command_texts('when -test "a OR b" {}'), [["when", "-test", "a OR b", ""]])

    def test_resolves_backslash_escapes_in_bare_words(self):
        self.assertEqual(command_texts(r"x -end nspin\ or\ npol"), [["x", "-end", "nspin or npol"]])

    def test_skips_comments_and_line_continuations(self):
        self.assertEqual(
            command_texts("# comment { not a word\nvar a \\\n -type REAL"), [["var", "a", "-type", "REAL"]]
        )

    def test_rejects_unbalanced_braces(self):
        with self.assertRaises(ValueError):
            TclTokenizer("info { open").commands()
