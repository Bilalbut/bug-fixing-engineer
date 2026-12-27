from datetime import date

from library.dates import open_days_between
from library.fines import fine_for
from library.members import Member


def test_third_late_day():
    assert fine_for(Member(1, "Ana"), date(2026, 3, 23), date(2026, 3, 26)) == 20


def test_sunday_is_not_counted():
    assert open_days_between(date(2026, 3, 27), date(2026, 3, 30)) == 2


def test_senior_fine_over_a_weekend():
    assert fine_for(Member(2, "Bo", "senior"), date(2026, 3, 20), date(2026, 3, 27)) == 40
