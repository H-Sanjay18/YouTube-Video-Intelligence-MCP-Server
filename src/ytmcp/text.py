"""Tiny shared text helper used by similarity, recommendations and playlist topic filters."""

from __future__ import annotations

import re

STOPWORDS = frozenset(
    """
    a an and are as at be by can do for from has have how i if in into is it its of on or our
    so that the their this to vs was what when where which who why will with you your
    video videos official full new best part episode minutes minute hours hour
    """.split()
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str | None) -> list[str]:
    """Lower-case word tokens without stopwords or single characters.

    >>> tokenize("Python Lists & List Comprehensions Explained!")
    ['python', 'lists', 'list', 'comprehensions', 'explained']
    """
    if not text:
        return []
    return [t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]
