"""Monthly reports for the library staff."""

from collections import Counter

from library.dates import days_after


def overdue(loans, today):
    """Return open loans that are late, the latest one first."""
    late = [x for x in loans if x.returned is None and today > x.due]
    return sorted(late, key=lambda x: x.due)


def most_borrowed(loans, top=3):
    """Return (isbn, count), most borrowed first, then by isbn."""
    counts = Counter(loan.isbn for loan in loans)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:top]


def average_loan_days(loans):
    """Return the average length of finished loans, or 0 without any."""
    finished = [x for x in loans if x.returned is not None]
    if not finished:
        return 0
    days = [days_after(x.start, x.returned) for x in finished]
    return sum(days) / len(finished)


def summary(loans, today):
    still_out = [x for x in loans if x.returned is None]
    return {
        "total": len(loans),
        "out": len(still_out),
        "overdue": len(overdue(loans, today)),
        "average_days": round(average_loan_days(loans), 1),
    }
