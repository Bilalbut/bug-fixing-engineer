"""Stock levels. Reserved items are promised to an order but not shipped."""


class OutOfStock(Exception):
    pass


class Stock:
    def __init__(self, levels=None):
        self._on_hand = dict(levels or {})
        self._reserved = {}

    def on_hand(self, sku):
        return self._on_hand.get(sku, 0)

    def reserved(self, sku):
        return self._reserved.get(sku, 0)

    def available(self, sku):
        return self.on_hand(sku) - self.reserved(sku)

    def restock(self, sku, quantity):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self._on_hand[sku] = self.on_hand(sku) + quantity

    def reserve(self, sku, quantity):
        if quantity > self.available(sku):
            raise OutOfStock(sku)
        self._reserved[sku] = self.reserved(sku) + quantity

    def release(self, sku, quantity):
        self._reserved[sku] = max(0, self.reserved(sku) - quantity)

    def ship(self, sku, quantity):
        self.release(sku, quantity)
        self._on_hand[sku] = self.on_hand(sku) - quantity

    def running_low(self, limit=5):
        """Return the skus that have fewer than `limit` items available."""
        return sorted(sku for sku in self._on_hand if self.available(sku) < limit)
