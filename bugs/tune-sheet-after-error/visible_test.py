import pytest

from sheet.book import Sheet
from sheet.tokens import FormulaError


def test_formula_works_after_the_cell_is_filled():
    sheet = Sheet()
    sheet.set("A1", 10)
    sheet.set("C1", "=A1/B1")
    with pytest.raises(FormulaError):
        sheet.get("C1")
    sheet.set("B1", 2)
    assert sheet.get("C1") == 5


def test_circle_is_reported():
    sheet = Sheet()
    sheet.set("A1", "=A1+1")
    with pytest.raises(FormulaError):
        sheet.get("A1")
