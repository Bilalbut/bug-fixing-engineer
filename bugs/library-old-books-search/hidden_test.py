from library.books import Book, Shelf
from library.finder import search


def make_shelf():
    shelf = Shelf()
    shelf.add(Book("7", "River Tales"))
    shelf.add(Book("8", "Stone Houses", "Ada River"))
    shelf.add(Book("9", "Night Sky", "Jon Pike"))
    return shelf


def test_title_and_author_are_both_searched():
    assert [b.isbn for b in search(make_shelf(), "RIVER")] == ["7", "8"]


def test_none_is_not_a_search_word():
    assert search(make_shelf(), "none") == []


def test_words_in_any_order():
    assert [b.isbn for b in search(make_shelf(), "pike night")] == ["9"]
