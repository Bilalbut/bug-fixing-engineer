"""Write a sheet as CSV or as a plain text table."""

from sheet.names import column_letters


def quote(text):
    """Quote a CSV field only when it needs it."""
    if any(mark in text for mark in ',"\n'):
        return '"' + text.replace('"', '""') + '"'
    return text


def to_csv(sheet):
    return "\n".join(",".join(quote(field) for field in row) for row in sheet.rows())


def to_table(sheet):
    """Return a text table with column letters and row numbers."""
    columns, _ = sheet.size()
    lines = [[""] + [column_letters(c) for c in range(1, columns + 1)]]
    for number, row in enumerate(sheet.rows(), start=1):
        lines.append([str(number)] + row)
    widths = [max(len(line[i]) for line in lines) for i in range(columns + 1)]
    padded = []
    for line in lines:
        cells = [text.rjust(width) for text, width in zip(line, widths)]
        padded.append(" | ".join(cells))
    return "\n".join(padded)
