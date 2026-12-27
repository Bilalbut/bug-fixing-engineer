from sheet.book import Sheet
from sheet.export import to_table


def test_table_with_26_columns():
    sheet = Sheet()
    sheet.set("Z1", 7)
    first_line, second_line = to_table(sheet).split("\n")
    assert first_line.endswith("Y | Z")
    assert second_line.endswith("7")


def test_small_table():
    sheet = Sheet()
    sheet.set("A1", 5)
    sheet.set("B1", "tea")
    assert to_table(sheet) == "  | A |   B\n1 | 5 | tea"
