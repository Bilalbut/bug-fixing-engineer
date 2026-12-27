"""Discount coupons."""

from dataclasses import dataclass
from datetime import date

from shop.money import percent_of


class CouponError(Exception):
    pass


@dataclass
class Coupon:
    code: str
    kind: str  # "percent" or "fixed"
    value: float
    minimum: int = 0
    last_day: date | None = None
    max_uses: int | None = None
    uses: int = 0


class CouponBook:
    def __init__(self, coupons=()):
        self._coupons = {c.code.upper(): c for c in coupons}

    def get(self, code):
        coupon = self._coupons.get(code.strip().upper())
        if coupon is None:
            raise CouponError(f"unknown coupon {code}")
        return coupon

    def check(self, code, subtotal, today):
        """Return the coupon, or raise CouponError with the reason."""
        coupon = self.get(code)
        if coupon.last_day is not None and today > coupon.last_day:
            raise CouponError("this coupon has expired")
        if coupon.max_uses is not None and coupon.uses >= coupon.max_uses:
            raise CouponError("this coupon has been used up")
        if subtotal < coupon.minimum:
            raise CouponError("the order is too small for this coupon")
        return coupon


def discount_for(coupon, subtotal):
    """Return the discount in cents, never more than the subtotal."""
    if coupon.kind == "percent":
        return percent_of(subtotal, coupon.value)
    if coupon.kind == "fixed":
        return min(int(coupon.value), subtotal)
    raise CouponError(f"unknown kind {coupon.kind}")
