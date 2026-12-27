from shop.cart import Cart
from shop.catalog import Catalog, Product
from shop.orders import OrderDesk
from shop.stock import Stock


def make_shop():
    stock = Stock({"tea": 5, "cup": 3})
    cart = Cart(Catalog([Product("tea", "Green tea", 450), Product("cup", "Blue cup", 900)]))
    return stock, cart, OrderDesk(stock)


def test_cancel_frees_the_stock():
    stock, cart, desk = make_shop()
    cart.set_quantity("tea", 4)
    order = desk.place(cart)
    desk.cancel(order.number)
    assert stock.available("tea") == 5


def test_placing_reserves_and_empties_the_cart():
    stock, cart, desk = make_shop()
    cart.set_quantity("cup", 2)
    order = desk.place(cart)
    assert stock.available("cup") == 1
    assert cart.count() == 0
    assert order.number == 1001
