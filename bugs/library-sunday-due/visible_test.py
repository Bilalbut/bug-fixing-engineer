from datetime import date

from library.books import Book, Shelf
from library.loans import LoanDesk
from library.members import Member


def lend_on(day):
    shelf = Shelf()
    shelf.add(Book("1", "Valley Birds"))
    return LoanDesk(shelf).lend("1", Member(1, "Ana"), day)


def test_due_date_is_not_a_sunday():
    assert lend_on(date(2026, 3, 1)).due == date(2026, 3, 23)


def test_due_date_on_a_weekday():
    assert lend_on(date(2026, 3, 4)).due == date(2026, 3, 25)
