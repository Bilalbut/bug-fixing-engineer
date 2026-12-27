from datetime import date

from library.loans import Loan
from library.reports import summary


def test_report_without_loans():
    assert summary([], date(2026, 3, 2)) == {"total": 0, "out": 0, "overdue": 0, "average_days": 0}


def test_report_with_finished_loans():
    loans = [
        Loan("a", None, date(2026, 3, 2), date(2026, 3, 23), returned=date(2026, 3, 6)),
        Loan("b", None, date(2026, 3, 2), date(2026, 3, 23), returned=date(2026, 3, 12)),
    ]
    assert summary(loans, date(2026, 3, 15))["average_days"] == 7
