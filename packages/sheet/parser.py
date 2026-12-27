"""Turn tokens into a tree. Each rule handles one level of priority.

compare -> sum -> product -> power -> sign -> value
"""

from sheet.tokens import FormulaError, tokenize

COMPARE = ("=", "<>", "<", ">", "<=", ">=")


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def peek(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return ("end", None)

    def take(self):
        token = self.peek()
        self.position += 1
        return token

    def next_is(self, *signs):
        kind, value = self.peek()
        return kind == "sign" and value in signs

    def expect(self, sign):
        if not self.next_is(sign):
            raise FormulaError(f"expected {sign}")
        self.take()

    def compare(self):
        left = self.sum()
        if self.next_is(*COMPARE):
            sign = self.take()[1]
            return ("math", sign, left, self.sum())
        return left

    def sum(self):
        left = self.product()
        while self.next_is("+", "-"):
            sign = self.take()[1]
            left = ("math", sign, left, self.product())
        return left

    def product(self):
        left = self.power()
        while self.next_is("*", "/"):
            sign = self.take()[1]
            left = ("math", sign, left, self.power())
        return left

    def power(self):
        base = self.sign()
        if self.next_is("^"):
            self.take()
            return ("math", "^", base, self.power())
        return base

    def sign(self):
        if self.next_is("-"):
            self.take()
            return ("negative", self.sign())
        return self.value()

    def value(self):
        kind, value = self.take()
        if kind in ("number", "text"):
            return ("value", value)
        if kind == "word":
            return self.word(value)
        if (kind, value) == ("sign", "("):
            inside = self.compare()
            self.expect(")")
            return inside
        raise FormulaError("the formula ends too early or has a stray sign")

    def word(self, name):
        if self.next_is("("):
            self.take()
            return ("call", name, self.arguments())
        if self.next_is(":"):
            self.take()
            return ("range", name, self.take()[1])
        return ("cell", name)

    def arguments(self):
        found = []
        while not self.next_is(")"):
            found.append(self.compare())
            if not self.next_is(")"):
                self.expect(",")
        self.take()
        return found


def parse(text):
    parser = Parser(tokenize(text))
    tree = parser.compare()
    if parser.peek()[0] != "end":
        raise FormulaError("there is extra text after the formula")
    return tree
