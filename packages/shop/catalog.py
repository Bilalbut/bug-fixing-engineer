"""The list of products that the shop sells."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: int
    category: str = "general"
    grams: int = 0


class Catalog:
    def __init__(self, products=()):
        self._products = {}
        for product in products:
            self.add(product)

    def add(self, product):
        if product.sku in self._products:
            raise ValueError(f"duplicate sku {product.sku}")
        self._products[product.sku] = product

    def get(self, sku):
        if sku not in self._products:
            raise KeyError(f"unknown sku {sku}")
        return self._products[sku]

    def in_category(self, category):
        found = [p for p in self._products.values() if p.category == category]
        return sorted(found, key=lambda p: p.name)

    def find(self, text):
        """Search product names, ignoring upper and lower case."""
        words = text.lower().split()
        found = []
        for product in self._products.values():
            name = product.name.lower()
            if all(word in name for word in words):
                found.append(product)
        return sorted(found, key=lambda p: p.price)

    def cheapest(self, category):
        products = self.in_category(category)
        if not products:
            return None
        return min(products, key=lambda p: p.price)
