import pytest

from sheet.book import Sheet
from sheet.tokens import FormulaError


def test_same_error_twice():
    sheet = Sheet()
    sheet.set("A1", "=1/B1")
    for _ in range(2):
        with pytest.raises(FormulaError, match="division"):
            sheet.get("A1")


def test_chain_after_an_average_error():
    sheet = Sheet()
    sheet.set("A1", "=AVERAGE(B1:B3)")
    sheet.set("A2", "=A1*2")
    with pytest.raises(FormulaError):
        sheet.get("A2")
    sheet.set("B2", 4)
    assert sheet.get("A2") == 8


def test_circle_is_reported_every_time():
    sheet = Sheet()
    sheet.set("A1", "=B1")
    sheet.set("B1", "=A1")
    for _ in range(2):
        with pytest.raises(FormulaError, match="itself"):
            sheet.get("A1")
