import pytest

from shop.cart import Cart
from shop.catalog import Catalog, Product


def make_cart():
    return Cart(Catalog([Product("pen", "Pen", 120), Product("ink", "Ink", 700), Product("pad", "Pad", 300)]))


def test_add_same_product_twice():
    cart = make_cart()
    cart.add("pen", 3)
    cart.add("pen", 2)
    assert cart.lines == {"pen": 5}


def test_add_different_products():
    cart = make_cart()
    cart.add("ink", 2)
    cart.add("pad")
    assert cart.lines == {"ink": 2, "pad": 1}
    assert cart.subtotal() == 1700


def test_wrong_input_is_still_refused():
    cart = make_cart()
    with pytest.raises(KeyError):
        cart.add("car")
    with pytest.raises(ValueError):
        cart.add("pen", 0)
    assert cart.lines == {}
