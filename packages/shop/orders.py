"""Placing, shipping and cancelling orders."""

from dataclasses import dataclass, field

from shop.money import format_cents
from shop.stock import OutOfStock


@dataclass
class Order:
    number: int
    lines: dict
    total: int
    status: str = "placed"
    notes: list = field(default_factory=list)


class OrderDesk:
    def __init__(self, stock, first_number=1001):
        self.stock = stock
        self.orders = {}
        self._next_number = first_number

    def place(self, cart):
        """Reserve the stock, save the order and empty the cart."""
        if not cart.lines:
            raise ValueError("the cart is empty")
        self._reserve_all(cart.lines)
        order = Order(self._next_number, dict(cart.lines), cart.totals().total)
        if cart.coupon is not None:
            cart.coupon.uses += 1
        self.orders[order.number] = order
        self._next_number += 1
        cart.clear()
        return order

    def _reserve_all(self, lines):
        done = []
        try:
            for sku, quantity in lines.items():
                self.stock.reserve(sku, quantity)
                done.append((sku, quantity))
        except OutOfStock:
            for sku, quantity in done:
                self.stock.release(sku, quantity)
            raise

    def ship(self, number):
        order = self._open_order(number)
        for sku, quantity in order.lines.items():
            self.stock.ship(sku, quantity)
        order.status = "shipped"

    def cancel(self, number, reason=""):
        order = self._open_order(number)
        for sku, quantity in order.lines.items():
            self.stock.release(sku, quantity)
        order.status = "cancelled"
        if reason:
            order.notes.append(reason)

    def _open_order(self, number):
        order = self.orders[number]
        if order.status != "placed":
            raise ValueError(f"order {number} is already {order.status}")
        return order

    def summary(self, number):
        order = self.orders[number]
        items = sum(order.lines.values())
        return f"#{order.number} {order.status}: {items} items, {format_cents(order.total)}"
