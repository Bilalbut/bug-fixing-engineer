"""Cell names such as B12, and ranges such as A1:C3."""

import re

CELL = re.compile(r"^([A-Z]+)([1-9][0-9]*)$")


def column_number(letters):
    """A is 1, Z is 26, AA is 27."""
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - ord("A") + 1
    return number


def column_letters(number):
    """The opposite of column_number."""
    letters = ""
    while number > 0:
        number, rest = divmod(number - 1, 26)
        letters = chr(ord("A") + rest) + letters
    return letters


def split_name(name):
    """Turn "B12" into (2, 12)."""
    match = CELL.match(name.strip().upper())
    if match is None:
        raise ValueError(f"not a cell name: {name}")
    return column_number(match.group(1)), int(match.group(2))


def join_name(column, row):
    return f"{column_letters(column)}{row}"


def cells_in_range(first, last):
    """List the names in a block, row by row. The corners can be swapped."""
    column_a, row_a = split_name(first)
    column_b, row_b = split_name(last)
    columns = range(min(column_a, column_b), max(column_a, column_b) + 1)
    rows = range(min(row_a, row_b), max(row_a, row_b) + 1)
    return [join_name(column, row) for row in rows for column in columns]
