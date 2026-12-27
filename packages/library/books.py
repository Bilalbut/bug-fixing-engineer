"""Books and the shelf that holds their copies."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    isbn: str
    title: str
    author: str | None = None
    year: int | None = None
    tags: tuple = ()


class Shelf:
    def __init__(self):
        self._books = {}
        self._copies = {}

    def add(self, book, copies=1):
        self._books[book.isbn] = book
        self._copies[book.isbn] = self._copies.get(book.isbn, 0) + copies

    def book(self, isbn):
        return self._books[isbn]

    def all_books(self):
        return list(self._books.values())

    def copies_in(self, isbn):
        return self._copies.get(isbn, 0)

    def take(self, isbn):
        if self.copies_in(isbn) == 0:
            raise LookupError(f"no copy of {isbn} on the shelf")
        self._copies[isbn] -= 1

    def put_back(self, isbn):
        self._copies[isbn] += 1
