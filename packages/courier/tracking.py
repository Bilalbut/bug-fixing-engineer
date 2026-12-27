"""The history of a parcel."""

NEXT_STEPS = {
    None: ("created",),
    "created": ("collected", "cancelled"),
    "collected": ("in van",),
    "in van": ("delivered", "missed"),
    "missed": ("in van", "returned"),
}


class Tracker:
    def __init__(self):
        self._history = {}

    def status(self, code):
        """Return the last step, or None for an unknown parcel."""
        history = self._history.get(code)
        if not history:
            return None
        return history[-1][1]

    def record(self, code, step, when):
        """Save a step. `when` is minutes since the start of the day."""
        now = self.status(code)
        if step not in NEXT_STEPS.get(now, ()):
            raise ValueError(f"{code} cannot go from {now} to {step}")
        self._history.setdefault(code, []).append((when, step))

    def attempts(self, code):
        """Count how often a van went out with this parcel."""
        return sum(1 for _, step in self._history.get(code, []) if step == "in van")

    def travel_minutes(self, code):
        """Return the minutes from collected to delivered, or None."""
        times = {step: when for when, step in self._history.get(code, [])}
        if "collected" not in times or "delivered" not in times:
            return None
        return times["delivered"] - times["collected"]

    def waiting(self):
        """Return the codes of parcels that are not finished yet."""
        finished = {"delivered", "returned", "cancelled"}
        return sorted(c for c in self._history if self.status(c) not in finished)
