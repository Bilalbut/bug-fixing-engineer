from shop.cart import Cart
from shop.catalog import Catalog, Product
from shop.coupons import Coupon, discount_for


def tax(price, percent):
    cart = Cart(Catalog([Product("x", "Thing", price)]), tax_percent=percent)
    cart.add("x")
    return cart.totals().tax


def test_other_amounts_round_up():
    assert tax(1234, 7.5) == 93
    assert tax(455, 19) == 86


def test_half_a_cent_rounds_up():
    assert tax(250, 5) == 13
    assert tax(50, 5) == 3


def test_small_parts_still_round_down():
    assert tax(1002, 20) == 200
    assert tax(1111, 10) == 111


def test_percent_coupon_uses_the_same_rounding():
    assert discount_for(Coupon("A", "percent", 15), 1177) == 177
