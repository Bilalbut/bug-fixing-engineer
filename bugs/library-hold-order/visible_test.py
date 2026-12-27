from datetime import date

from library.books import Book, Shelf
from library.loans import LoanDesk
from library.members import Member


def test_longest_waiting_member_gets_the_book():
    shelf = Shelf()
    shelf.add(Book("1", "Valley Birds"))
    desk = LoanDesk(shelf)
    loan = desk.lend("1", Member(1, "Ana"), date(2026, 3, 2))
    desk.holds.place("1", 40)
    desk.holds.place("1", 41)
    _, next_member = desk.take_back(loan, date(2026, 3, 9))
    assert next_member == 40


def test_nobody_is_waiting():
    shelf = Shelf()
    shelf.add(Book("1", "Valley Birds"))
    desk = LoanDesk(shelf)
    loan = desk.lend("1", Member(1, "Ana"), date(2026, 3, 2))
    assert desk.take_back(loan, date(2026, 3, 9)) == (0, None)
