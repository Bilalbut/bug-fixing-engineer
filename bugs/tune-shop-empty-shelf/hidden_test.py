from shop.catalog import Catalog, Product


def test_other_category_is_empty():
    catalog = Catalog([Product("a", "Ball", 500, "toys")])
    assert catalog.cheapest("books") is None


def test_still_finds_the_cheapest():
    catalog = Catalog([Product("a", "Ball", 500, "toys"), Product("c", "Dice", 90, "toys")])
    assert catalog.cheapest("toys").name == "Dice"
