"""A small store that keeps only the most recently used answers."""

from collections import OrderedDict


class RecentStore:
    def __init__(self, size=50):
        self.size = size
        self._items = OrderedDict()

    def get(self, key):
        """Return the saved answer or None, and mark it as used."""
        if key not in self._items:
            return None
        self._items.move_to_end(key)
        return self._items[key]

    def put(self, key, value):
        self._items[key] = value
        self._items.move_to_end(key)
        while len(self._items) > self.size:
            self._items.popitem(last=False)

    def clear(self):
        self._items.clear()

    def __len__(self):
        return len(self._items)
