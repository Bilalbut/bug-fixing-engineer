"""The sheet itself: it stores cells and remembers worked out values."""

from sheet.evaluate import cells_used, evaluate
from sheet.functions import show
from sheet.names import join_name, split_name
from sheet.parser import parse
from sheet.tokens import FormulaError


class Sheet:
    def __init__(self):
        self._content = {}
        self._trees = {}
        self._readers = {}
        self._values = {}
        self._busy = set()

    def set(self, name, content):
        """Store a number, a text or a formula that starts with =."""
        name = self._clean(name)
        self._unlink(name)
        self._content[name] = content
        if isinstance(content, str) and content.startswith("="):
            tree = parse(content[1:])
            self._trees[name] = tree
            for source in cells_used(tree):
                self._readers.setdefault(source, set()).add(name)
        self._forget(name)

    def clear(self, name):
        name = self._clean(name)
        self._unlink(name)
        self._content.pop(name, None)
        self._forget(name)

    def get(self, name):
        """Return the value of a cell, or None when it is empty."""
        name = self._clean(name)
        if name not in self._trees:
            return self._content.get(name)
        if name not in self._values:
            self._values[name] = self._work_out(name)
        return self._values[name]

    def _work_out(self, name):
        if name in self._busy:
            raise FormulaError(f"{name} depends on itself")
        self._busy.add(name)
        try:
            return evaluate(self._trees[name], self.get)
        finally:
            self._busy.discard(name)

    def _unlink(self, name):
        self._trees.pop(name, None)
        for readers in self._readers.values():
            readers.discard(name)

    def _forget(self, name, seen=None):
        """Drop saved values that are out of date after a change."""
        seen = set() if seen is None else seen
        if name in seen:
            return
        seen.add(name)
        self._values.pop(name, None)
        for reader in self._readers.get(name, ()):
            self._forget(reader, seen)

    def size(self):
        """Return (columns, rows) of the used area."""
        places = [split_name(name) for name in self._content]
        if not places:
            return 0, 0
        return max(c for c, _ in places), max(r for _, r in places)

    def rows(self):
        columns, rows = self.size()
        for row in range(1, rows + 1):
            yield [show(self.get(join_name(c, row))) for c in range(1, columns + 1)]

    @staticmethod
    def _clean(name):
        column, row = split_name(name)
        return join_name(column, row)
