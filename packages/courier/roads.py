"""The road map and the search for the shortest route."""

import heapq


class NoRoute(Exception):
    pass


class RoadMap:
    def __init__(self):
        self._roads = {}

    def add_road(self, a, b, km, toll=False):
        """Roads can be used in both directions."""
        self._roads.setdefault(a, []).append((b, km, toll))
        self._roads.setdefault(b, []).append((a, km, toll))

    def neighbours(self, place, avoid_tolls=False):
        for other, km, toll in self._roads.get(place, []):
            if not (avoid_tolls and toll):
                yield other, km

    def shortest(self, start, goal, avoid_tolls=False):
        """Return (km, list of places). Uses Dijkstra's search."""
        queue = [(0, start, [start])]
        done = set()
        while queue:
            km, place, path = heapq.heappop(queue)
            if place == goal:
                return km, path
            if place in done:
                continue
            done.add(place)
            for other, length in self.neighbours(place, avoid_tolls):
                if other not in done:
                    heapq.heappush(queue, (km + length, other, path + [other]))
        raise NoRoute(f"no route from {start} to {goal}")
