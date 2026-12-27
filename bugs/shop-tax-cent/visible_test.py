from shop.cart import Cart
from shop.catalog import Catalog, Product


def make_cart(price, tax):
    cart = Cart(Catalog([Product("x", "Thing", price)]), tax_percent=tax)
    cart.add("x")
    return cart


def test_tax_on_small_amount():
    assert make_cart(999, 20).totals().tax == 200


def test_tax_on_round_amount():
    assert make_cart(1000, 20).totals().tax == 200


def test_total_without_tax():
    assert make_cart(1000, 0).totals().total == 1000
