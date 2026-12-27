"""Zones are chosen by the first letters or digits of a postcode."""

DEFAULT_ZONE = "national"


class ZoneMap:
    def __init__(self, prefixes):
        self._prefixes = {self.clean(p): zone for p, zone in prefixes.items()}

    @staticmethod
    def clean(postcode):
        return postcode.replace(" ", "").upper()

    def zone_of(self, postcode):
        """The longest prefix that fits wins."""
        code = self.clean(postcode)
        for length in range(len(code), 0, -1):
            if code[:length] in self._prefixes:
                return self._prefixes[code[:length]]
        return DEFAULT_ZONE

    def zones(self):
        return sorted(set(self._prefixes.values()) | {DEFAULT_ZONE})
