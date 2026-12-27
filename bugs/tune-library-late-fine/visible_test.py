from datetime import date

from library.books import Book, Shelf
from library.loans import LoanDesk
from library.members import Member


def fine_when_returned(day):
    shelf = Shelf()
    shelf.add(Book("1", "Valley Birds"))
    desk = LoanDesk(shelf)
    loan = desk.lend("1", Member(1, "Ana"), date(2026, 3, 2))
    assert loan.due == date(2026, 3, 23)
    return desk.take_back(loan, day)[0]


def test_two_late_days_are_free():
    assert fine_when_returned(date(2026, 3, 25)) == 0


def test_book_on_time():
    assert fine_when_returned(date(2026, 3, 20)) == 0
