"""Finding free time in a day."""

from planner.times import merge_ranges

WORK_START = 9 * 60
WORK_END = 17 * 60


def busy_ranges(diary, day, room=None, person=None):
    ranges = []
    for event in diary.on_day(day):
        if room is not None and event.room != room:
            continue
        if person is not None and person not in event.people:
            continue
        ranges.append(event.span)
    return merge_ranges(ranges)


def free_ranges(diary, day, room=None, person=None, start=WORK_START, end=WORK_END):
    """Return the gaps between events inside working hours."""
    free = []
    cursor = start
    for busy_start, busy_end in busy_ranges(diary, day, room, person):
        if busy_start > cursor:
            free.append((cursor, min(busy_start, end)))
        cursor = max(cursor, busy_end)
        if cursor >= end:
            break
    if cursor < end:
        free.append((cursor, end))
    return free


def first_gap(diary, day, minutes, room=None, person=None):
    """Return the first start time with enough free minutes, or None."""
    for start, end in free_ranges(diary, day, room, person):
        if end - start >= minutes:
            return start
    return None


def busy_minutes(diary, day, room=None, person=None):
    return sum(end - start for start, end in busy_ranges(diary, day, room, person))
