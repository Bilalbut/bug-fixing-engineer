from sheet.book import Sheet


def test_round_to_two_digits():
    sheet = Sheet()
    sheet.set("A1", 3.14159)
    sheet.set("A2", "=ROUND(A1, 2)")
    assert sheet.get("A2") == 3.14


def test_round_without_digits():
    sheet = Sheet()
    sheet.set("A1", 2.7)
    sheet.set("A2", "=ROUND(A1)")
    assert sheet.get("A2") == 3
