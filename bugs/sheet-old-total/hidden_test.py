import pytest

from sheet.book import Sheet
from sheet.tokens import FormulaError


def test_long_chain():
    sheet = Sheet()
    sheet.set("A1", 1)
    for row in range(2, 9):
        sheet.set(f"A{row}", f"=A{row - 1}+1")
    assert sheet.get("A8") == 8
    sheet.set("A1", 100)
    assert sheet.get("A8") == 107


def test_ranges_and_clear():
    sheet = Sheet()
    sheet.set("A1", 5)
    sheet.set("A2", 6)
    sheet.set("B1", "=SUM(A1:A2)")
    sheet.set("C1", "=B1*10")
    assert sheet.get("C1") == 110
    sheet.clear("A2")
    assert sheet.get("C1") == 50


def test_formula_replaced_in_the_middle():
    sheet = Sheet()
    sheet.set("A1", 2)
    sheet.set("B1", "=A1")
    sheet.set("C1", "=B1")
    sheet.set("D1", "=C1")
    assert sheet.get("D1") == 2
    sheet.set("B1", "=A1*50")
    assert sheet.get("D1") == 100


def test_circle_is_reported():
    sheet = Sheet()
    sheet.set("A1", "=B1")
    sheet.set("B1", "=A1")
    with pytest.raises(FormulaError):
        sheet.get("A1")
