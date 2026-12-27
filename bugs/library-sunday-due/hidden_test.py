from datetime import date

from library.books import Book, Shelf
from library.loans import LoanDesk
from library.members import Member


def desk(holidays=()):
    shelf = Shelf()
    shelf.add(Book("1", "Valley Birds"))
    return LoanDesk(shelf, holidays)


def test_saturday_is_a_fine_due_date():
    loan = desk().lend("1", Member(1, "Ana"), date(2026, 3, 7))
    assert loan.due == date(2026, 3, 28)


def test_child_loan_due_on_sunday_moves_to_monday():
    loan = desk().lend("1", Member(2, "Bo", "child"), date(2026, 5, 3))
    assert loan.due == date(2026, 5, 18)


def test_sunday_then_holiday():
    loan = desk([date(2026, 5, 18)]).lend("1", Member(2, "Bo", "child"), date(2026, 5, 3))
    assert loan.due == date(2026, 5, 19)


def test_sunday_is_free_in_a_fine():
    counter = desk()
    member = Member(1, "Ana")
    loan = counter.lend("1", member, date(2026, 3, 6))
    assert loan.due == date(2026, 3, 27)
    fine, _ = counter.take_back(loan, date(2026, 3, 31))
    assert fine == 20
