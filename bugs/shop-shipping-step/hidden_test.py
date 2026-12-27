import pytest

from shop.cart import Cart
from shop.catalog import Catalog, Product


def shipping(grams, price=1000):
    cart = Cart(Catalog([Product("box", "Box", price, grams=grams)]))
    cart.add("box")
    return cart.totals().shipping


def test_other_exact_limits():
    assert shipping(500) == 390
    assert shipping(5000) == 890
    assert shipping(20000) == 1490


def test_just_above_a_limit():
    assert shipping(501) == 590
    assert shipping(2001) == 890


def test_free_and_too_heavy():
    assert shipping(900, price=7500) == 0
    assert shipping(0) == 0
    with pytest.raises(ValueError):
        shipping(20001)
