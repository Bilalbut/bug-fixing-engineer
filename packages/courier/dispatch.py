"""Plan routes and fill vans."""

from dataclasses import dataclass, field

from courier.recent import RecentStore


@dataclass
class Van:
    name: str
    max_kg: float
    pays_tolls: bool = True
    load: list = field(default_factory=list)

    def loaded_kg(self):
        return sum(parcel.kg for parcel in self.load)

    def has_room(self, parcel):
        return self.loaded_kg() + parcel.kg <= self.max_kg


class Dispatcher:
    def __init__(self, road_map, depot, km_per_hour=60):
        self.road_map = road_map
        self.depot = depot
        self.km_per_hour = km_per_hour
        self._routes = RecentStore()

    def route(self, van, goal):
        """Return (km, places) from the depot to the goal for this van."""
        avoid_tolls = not van.pays_tolls
        key = (goal, avoid_tolls)
        found = self._routes.get(key)
        if found is None:
            found = self.road_map.shortest(self.depot, goal, avoid_tolls)
            self._routes.put(key, found)
        return found

    def minutes(self, van, goal, stop_minutes=5):
        """Return the driving time plus the time for the delivery."""
        km, _ = self.route(van, goal)
        return round(km / self.km_per_hour * 60) + stop_minutes

    def fill(self, vans, parcels):
        """Put the heaviest parcels in first. Return what did not fit."""
        left = []
        for parcel in sorted(parcels, key=lambda p: -p.kg):
            van = next((v for v in vans if v.has_room(parcel)), None)
            if van is None:
                left.append(parcel)
            else:
                van.load.append(parcel)
        return left
