from shop.cart import Cart
from shop.catalog import Catalog, Product


def make_cart():
    return Cart(Catalog([Product("tea", "Green tea", 450), Product("cup", "Blue cup", 900)]))


def test_add_first_product():
    cart = make_cart()
    cart.add("tea")
    assert cart.lines == {"tea": 1}


def test_quantity_can_be_set():
    cart = make_cart()
    cart.set_quantity("cup", 2)
    assert cart.count() == 2
    assert cart.subtotal() == 1800
