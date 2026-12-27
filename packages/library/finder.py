"""Finding books by text, tag or year."""


def matches(book, words):
    """Every word must appear in the title or in the author name."""
    text = f"{book.title} {book.author or ''}".lower()
    return all(word in text for word in words)


def search(shelf, query):
    words = query.lower().split()
    if not words:
        return []
    found = [book for book in shelf.all_books() if matches(book, words)]
    return sorted(found, key=lambda book: book.title.lower())


def by_author(shelf):
    """Group titles by author. Books without an author go under Unknown."""
    groups = {}
    for book in shelf.all_books():
        author = (book.author or "Unknown").strip()
        groups.setdefault(author, []).append(book.title)
    return {author: sorted(titles) for author, titles in sorted(groups.items())}


def with_tag(shelf, tag):
    return [book for book in shelf.all_books() if tag in book.tags]


def published_between(shelf, first, last):
    """Return books by year, oldest first. Unknown years are left out."""
    dated = [book for book in shelf.all_books() if book.year is not None]
    chosen = [book for book in dated if first <= book.year <= last]
    return sorted(chosen, key=lambda book: book.year)
