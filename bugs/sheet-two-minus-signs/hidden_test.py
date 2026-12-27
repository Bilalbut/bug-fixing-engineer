from sheet.book import Sheet


def value(formula):
    sheet = Sheet()
    sheet.set("B1", 40)
    sheet.set("B2", 15)
    sheet.set("A1", formula)
    return sheet.get("A1")


def test_minus_then_plus():
    assert value("=10-4+3") == 9


def test_long_chain_with_cells():
    assert value("=B1-B2-5-5+1") == 16


def test_brackets_and_products():
    assert value("=50-(20-5)") == 35
    assert value("=20-2*3-4") == 10
    assert value("=100/5/2") == 10


def test_compare_two_sums():
    assert value("=IF(9-3-3=3, 1, 2)") == 1
