"""Lending books and taking them back."""

from dataclasses import dataclass
from datetime import date, timedelta

from library.dates import next_open_day
from library.fines import fine_for
from library.holds import HoldList
from library.members import can_borrow, loan_days

MAX_RENEWALS = 2


@dataclass
class Loan:
    isbn: str
    member: object
    start: date
    due: date
    returned: date | None = None
    renewals: int = 0


class LoanDesk:
    def __init__(self, shelf, holidays=()):
        self.shelf = shelf
        self.holidays = tuple(holidays)
        self.holds = HoldList()
        self.loans = []

    def open_loans(self, member):
        return [x for x in self.loans if x.member == member and x.returned is None]

    def lend(self, isbn, member, today):
        if not can_borrow(member, len(self.open_loans(member))):
            raise PermissionError(f"{member.name} cannot borrow more books")
        self.shelf.take(isbn)
        loan = Loan(isbn, member, today, self._due_date(member, today))
        self.loans.append(loan)
        return loan

    def _due_date(self, member, start):
        due = start + timedelta(days=loan_days(member))
        return next_open_day(due, self.holidays)

    def renew(self, loan, today):
        if loan.renewals >= MAX_RENEWALS:
            raise ValueError("this loan cannot be renewed again")
        if today > loan.due:
            raise ValueError("a late loan cannot be renewed")
        loan.due = self._due_date(loan.member, today)
        loan.renewals += 1

    def take_back(self, loan, today):
        """Return (fine in cents, number of the member who gets it next)."""
        loan.returned = today
        self.shelf.put_back(loan.isbn)
        fine = fine_for(loan.member, loan.due, today, self.holidays)
        return fine, self.holds.next_member(loan.isbn)
