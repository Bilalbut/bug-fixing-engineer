from sheet.book import Sheet
from sheet.names import cells_in_range, column_letters, column_number


def test_letters_and_numbers_agree():
    for number in range(1, 800):
        assert column_number(column_letters(number)) == number


def test_known_columns():
    assert [column_letters(n) for n in (1, 26, 27, 52, 53, 702, 703)] == [
        "A", "Z", "AA", "AZ", "BA", "ZZ", "AAA"]


def test_range_over_z():
    assert cells_in_range("Y2", "AA2") == ["Y2", "Z2", "AA2"]


def test_sum_over_z():
    sheet = Sheet()
    sheet.set("Z1", 4)
    sheet.set("AZ1", 6)
    sheet.set("A2", "=SUM(A1:BA1)")
    assert sheet.get("A2") == 10
