"""Tokenization utilities for the tiny inference pipeline."""

import re


# Deliberately simplistic: split on whitespace only.
_WHITESPACE_RE = re.compile(r"\S+")


def tokenize(text: str) -> list[str]:
    """Return a list of tokens for *text*.

    The baseline implementation only splits on whitespace.  Punctuation stays
    glued to words, so "hello," is one token instead of two.
    """
    if not text:
        return []
    return _WHITESPACE_RE.findall(text.lower())


def count_tokens(text: str) -> int:
    """Return the number of tokens in *text*."""
    return len(tokenize(text))
