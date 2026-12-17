"""
Converts helpdoc documentation markup into the plain one-line text used in ESSE descriptions.
"""

import re

MARKUP_PATTERN = re.compile(r"@(?:ref|b|i|tt|link)\s+|@br\b")


def clean_documentation_text(text: str) -> str:
    return " ".join(MARKUP_PATTERN.sub("", text or "").split())


def join_documentation_texts(texts) -> str:
    return " ".join(cleaned for cleaned in (clean_documentation_text(text) for text in texts) if cleaned)
