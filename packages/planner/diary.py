"""The diary keeps all events and checks for double bookings."""

from planner.times import overlaps


class Conflict(Exception):
    def __init__(self, event, other):
        super().__init__(f"{event.title} clashes with {other.title}")
        self.other = other


class Diary:
    def __init__(self):
        self._events = []
        self._by_day = {}

    def add(self, event):
        clash = self.find_clash(event)
        if clash is not None:
            raise Conflict(event, clash)
        self._events.append(event)
        self._by_day.pop(event.day, None)
        return event

    def add_all(self, events):
        """Add every event, or none of them if one clashes."""
        added = []
        try:
            for event in events:
                added.append(self.add(event))
        except Conflict:
            for event in added:
                self.remove(event)
            raise
        return added

    def remove(self, event):
        self._events.remove(event)
        self._by_day.pop(event.day, None)

    def move(self, event, new_day):
        """Move an event to another day, unless it clashes there."""
        moved = event.on(new_day)
        clash = self.find_clash(moved)
        if clash is not None:
            raise Conflict(moved, clash)
        self._events[self._events.index(event)] = moved
        self._by_day.pop(event.day, None)
        self._by_day.pop(new_day, None)
        return moved

    def on_day(self, day):
        """Return the events of one day in order of start time."""
        if day not in self._by_day:
            today = [e for e in self._events if e.day == day]
            self._by_day[day] = sorted(today, key=lambda e: e.start)
        return list(self._by_day[day])

    def find_clash(self, event):
        for other in self._events:
            same_place = other.day == event.day and other.room == event.room
            if same_place and overlaps(event.span, other.span):
                return other
        return None
