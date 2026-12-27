"""The shopping cart and its totals."""

from dataclasses import dataclass

from shop.coupons import discount_for
from shop.money import percent_of
from shop.shipping import shipping_for


@dataclass(frozen=True)
class Totals:
    subtotal: int
    discount: int
    shipping: int
    tax: int

    @property
    def total(self):
        return self.subtotal - self.discount + self.shipping + self.tax


class Cart:
    def __init__(self, catalog, tax_percent=20):
        self.catalog = catalog
        self.tax_percent = tax_percent
        self.lines = {}
        self.coupon = None

    def add(self, sku, quantity=1):
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.catalog.get(sku)
        self.lines[sku] = self.lines.get(sku, 0) + quantity

    def set_quantity(self, sku, quantity):
        """Change a line. A quantity of 0 removes it."""
        if quantity < 0:
            raise ValueError("quantity cannot be negative")
        if quantity == 0:
            self.lines.pop(sku, None)
        else:
            self.lines[sku] = quantity

    def use_coupon(self, coupon):
        self.coupon = coupon

    def clear(self):
        self.lines.clear()
        self.coupon = None

    def count(self):
        return sum(self.lines.values())

    def grams(self):
        return sum(self.catalog.get(sku).grams * n for sku, n in self.lines.items())

    def subtotal(self):
        return sum(self.catalog.get(sku).price * n for sku, n in self.lines.items())

    def totals(self):
        subtotal = self.subtotal()
        discount = discount_for(self.coupon, subtotal) if self.coupon else 0
        shipping = shipping_for(self.grams(), subtotal)
        tax = percent_of(subtotal - discount, self.tax_percent)
        return Totals(subtotal, discount, shipping, tax)
