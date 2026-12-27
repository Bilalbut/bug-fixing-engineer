from library.books import Book, Shelf
from library.finder import search


def test_search_with_a_book_without_author():
    shelf = Shelf()
    shelf.add(Book("1", "Songs of the Valley"))
    shelf.add(Book("2", "Valley Birds", "Mira Holt"))
    assert [b.isbn for b in search(shelf, "valley")] == ["1", "2"]


def test_search_by_author():
    shelf = Shelf()
    shelf.add(Book("2", "Valley Birds", "Mira Holt"))
    assert [b.isbn for b in search(shelf, "holt birds")] == ["2"]
