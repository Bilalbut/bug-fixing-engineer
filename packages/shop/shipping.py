"""Shipping prices by weight."""

# Each row is (heaviest parcel in grams, price in cents).
PRICES = [(500, 390), (2000, 590), (5000, 890), (20000, 1490)]
FREE_FROM = 7500


def shipping_for(grams, subtotal):
    """Return the shipping price for one order."""
    if grams == 0:
        return 0
    if subtotal >= FREE_FROM:
        return 0
    for limit, price in PRICES:
        if grams <= limit:
            return price
    raise ValueError("this order is too heavy to ship")
