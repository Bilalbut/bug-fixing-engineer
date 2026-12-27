"""Cut a formula into small pieces, called tokens."""

import re

PATTERN = re.compile(
    r"\s*(?:(?P<number>\d+\.?\d*)"
    r"|(?P<text>\"[^\"]*\")"
    r"|(?P<word>[A-Za-z]+[0-9]*)"
    r"|(?P<sign><=|>=|<>|[-+*/^(),:<>=]))"
)


class FormulaError(Exception):
    pass


def tokenize(text):
    """Return a list of (kind, value) pairs."""
    tokens = []
    position = 0
    text = text.rstrip()
    while position < len(text):
        match = PATTERN.match(text, position)
        if match is None:
            raise FormulaError(f"cannot read {text[position:]!r}")
        kind = match.lastgroup
        value = match.group(kind)
        if kind == "number":
            value = float(value)
        elif kind == "text":
            value = value[1:-1]
        elif kind == "word":
            value = value.upper()
        tokens.append((kind, value))
        position = match.end()
    return tokens
