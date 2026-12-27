from datetime import date

from library.loans import Loan
from library.reports import average_loan_days, summary


def test_only_open_loans():
    loans = [Loan("a", None, date(2026, 5, 4), date(2026, 5, 25))]
    result = summary(loans, date(2026, 5, 26))
    assert result == {"total": 1, "out": 1, "overdue": 1, "average_days": 0}


def test_average_is_zero_without_finished_loans():
    assert average_loan_days([]) == 0


def test_average_ignores_open_loans():
    loans = [
        Loan("a", None, date(2026, 5, 4), date(2026, 5, 25), returned=date(2026, 5, 9)),
        Loan("b", None, date(2026, 5, 4), date(2026, 5, 25)),
    ]
    assert average_loan_days(loans) == 5
