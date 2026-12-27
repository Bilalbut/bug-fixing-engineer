"""Times of day are whole minutes after midnight."""

DAY_END = 24 * 60


def parse_time(text):
    """Read "14:30", "9:05" or just "9"."""
    hours, _, minutes = text.strip().partition(":")
    value = int(hours) * 60 + int(minutes or 0)
    if not 0 <= value <= DAY_END:
        raise ValueError(f"not a time of day: {text}")
    return value


def format_time(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def overlaps(first, second):
    """Tell if two (start, end) ranges share any time."""
    return first[0] < second[1] and second[0] < first[1]


def merge_ranges(ranges):
    """Join ranges that touch or overlap, sorted by start."""
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            last_start, last_end = merged[-1]
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def format_length(minutes):
    """Return text such as 1h 30m."""
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours}h {rest}m"
    return f"{hours}h" if hours else f"{rest}m"
