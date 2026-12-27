from sheet.book import Sheet


def value(formula):
    sheet = Sheet()
    sheet.set("A1", formula)
    return sheet.get("A1")


def test_take_away_twice():
    assert value("=100-30-20") == 50


def test_simple_sums():
    assert value("=100-30") == 70
    assert value("=1+2+3") == 6
    assert value("=2+3*4") == 14
