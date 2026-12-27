"""One event in a room."""

from dataclasses import dataclass, replace
from datetime import date

from planner.times import format_time, parse_time


@dataclass(frozen=True)
class Event:
    title: str
    day: date
    start: int
    end: int
    room: str = "main"
    people: tuple = ()

    @property
    def span(self):
        return self.start, self.end

    @property
    def length(self):
        return self.end - self.start

    def on(self, day):
        """Return a copy of this event on another day."""
        return replace(self, day=day)

    def label(self):
        return f"{format_time(self.start)}-{format_time(self.end)} {self.title}"


def make_event(title, day, start, end, room="main", people=()):
    """Build an event from times written as text."""
    first, last = parse_time(start), parse_time(end)
    if last <= first:
        raise ValueError("an event must end after it starts")
    return Event(title.strip(), day, first, last, room, tuple(people))
