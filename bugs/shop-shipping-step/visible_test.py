from shop.cart import Cart
from shop.catalog import Catalog, Product


def shipping(grams, count=1):
    cart = Cart(Catalog([Product("box", "Box", 1000, grams=grams)]))
    cart.add("box", count)
    return cart.totals().shipping


def test_exactly_two_kilos():
    assert shipping(1000, 2) == 590


def test_light_and_heavy_parcels():
    assert shipping(300) == 390
    assert shipping(4500) == 890
