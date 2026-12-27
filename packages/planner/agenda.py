"""Text output: the daily agenda and a CSV export."""

from planner.freetime import busy_minutes
from planner.times import format_length, format_time


def day_agenda(diary, day):
    """Return the agenda of one day as text."""
    events = diary.on_day(day)
    title = day.strftime("%a %d %b %Y")
    if not events:
        return f"{title}\n  nothing planned"
    lines = [title]
    for event in events:
        people = f" ({', '.join(event.people)})" if event.people else ""
        lines.append(f"  {event.label()} [{event.room}]{people}")
    lines.append(f"  busy for {format_length(busy_minutes(diary, day))}")
    return "\n".join(lines)


def to_csv(events):
    rows = ["day,start,end,room,title"]
    for event in sorted(events, key=lambda e: (e.day, e.start)):
        title = event.title.replace('"', '""')
        times = f"{format_time(event.start)},{format_time(event.end)}"
        rows.append(f'{event.day.isoformat()},{times},{event.room},"{title}"')
    return "\n".join(rows)
