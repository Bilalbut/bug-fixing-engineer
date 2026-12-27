from shop.cart import Cart
from shop.catalog import Catalog, Product
from shop.orders import OrderDesk
from shop.stock import Stock


def make_shop():
    stock = Stock({"pen": 10, "ink": 6})
    cart = Cart(Catalog([Product("pen", "Pen", 100), Product("ink", "Ink", 700)]), tax_percent=0)
    return stock, cart, OrderDesk(stock)


def test_cancel_with_two_products():
    stock, cart, desk = make_shop()
    cart.set_quantity("pen", 7)
    cart.set_quantity("ink", 6)
    order = desk.place(cart)
    desk.cancel(order.number, "changed my mind")
    assert (stock.available("pen"), stock.available("ink")) == (10, 6)
    assert order.notes == ["changed my mind"]


def test_shipping_lowers_the_stock():
    stock, cart, desk = make_shop()
    cart.set_quantity("ink", 2)
    order = desk.place(cart)
    desk.ship(order.number)
    assert stock.on_hand("ink") == 4
    assert stock.reserved("ink") == 0


def test_second_order_does_not_change_the_first():
    _, cart, desk = make_shop()
    cart.set_quantity("pen", 3)
    first = desk.place(cart)
    cart.set_quantity("ink", 1)
    desk.place(cart)
    assert first.lines == {"pen": 3}
    assert desk.summary(first.number) == "#1001 placed: 3 items, $3.00"


def test_cart_is_empty_after_the_order():
    _, cart, desk = make_shop()
    cart.set_quantity("pen", 1)
    desk.place(cart)
    assert cart.lines == {}
