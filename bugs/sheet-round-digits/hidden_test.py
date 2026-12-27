from sheet.book import Sheet


def value(formula, **cells):
    sheet = Sheet()
    for name, content in cells.items():
        sheet.set(name, content)
    sheet.set("Z1", formula)
    return sheet.get("Z1")


def test_one_and_three_digits():
    assert value("=ROUND(B2, 1)", B2=9.87) == 9.9
    assert value("=ROUND(B2 / 3, 3)", B2=1) == 0.333


def test_digits_from_another_cell():
    assert value("=ROUND(A1, A2)", A1=1.2345, A2=2) == 1.23


def test_zero_digits():
    assert value("=ROUND(A1, 0)", A1=7.6) == 8
