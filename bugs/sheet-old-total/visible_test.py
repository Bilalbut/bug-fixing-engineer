from sheet.book import Sheet


def test_total_of_totals():
    sheet = Sheet()
    sheet.set("A1", 10)
    sheet.set("B1", "=A1*2")
    sheet.set("C1", "=B1+1")
    assert sheet.get("C1") == 21
    sheet.set("A1", 20)
    assert sheet.get("B1") == 40
    assert sheet.get("C1") == 41


def test_direct_total():
    sheet = Sheet()
    sheet.set("A1", 10)
    sheet.set("B1", "=A1*2")
    assert sheet.get("B1") == 20
    sheet.set("A1", 3)
    assert sheet.get("B1") == 6
