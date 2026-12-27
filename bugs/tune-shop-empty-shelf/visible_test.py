from shop.catalog import Catalog, Product


def test_empty_category():
    assert Catalog().cheapest("toys") is None


def test_cheapest_product():
    catalog = Catalog([Product("a", "Ball", 500, "toys"), Product("b", "Kite", 300, "toys")])
    assert catalog.cheapest("toys").sku == "b"
