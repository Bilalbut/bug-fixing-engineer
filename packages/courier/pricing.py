"""What it costs to send parcels. Amounts are cents."""

import math

from courier.parcels import billed_weight

# zone: (base price, price for each started kg above the first)
RATES = {
    "city": (450, 60),
    "region": (650, 90),
    "national": (890, 140),
    "island": (1590, 260),
}
FRAGILE_FEE = 250
EXPRESS_FACTOR = 1.5


def quote(parcel, zone_map, express=False):
    """Return the price of one parcel."""
    base, per_kg = RATES[zone_map.zone_of(parcel.postcode)]
    extra_kg = max(0, math.ceil(billed_weight(parcel)) - 1)
    price = base + extra_kg * per_kg
    if express:
        price = round(price * EXPRESS_FACTOR)
    if parcel.fragile:
        price += FRAGILE_FEE
    return price


def quote_all(parcels, zone_map, express=False):
    """Price several parcels. From 10 parcels on there is 10 percent off."""
    total = sum(quote(parcel, zone_map, express) for parcel in parcels)
    if len(parcels) >= 10:
        total -= total // 10
    return total
