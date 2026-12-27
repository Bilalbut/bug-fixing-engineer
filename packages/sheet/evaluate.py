"""Work out the value of a formula tree."""

import operator

from sheet.functions import FUNCTIONS
from sheet.names import cells_in_range
from sheet.tokens import FormulaError

MATH = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "^": operator.pow,
    "=": operator.eq,
    "<>": operator.ne,
    "<": operator.lt,
    ">": operator.gt,
    "<=": operator.le,
    ">=": operator.ge,
}


def evaluate(tree, get_cell):
    """`get_cell` returns the value of a cell by its name."""
    kind = tree[0]
    if kind == "value":
        return tree[1]
    if kind == "cell":
        value = get_cell(tree[1])
        return 0 if value is None else value
    if kind == "negative":
        return -evaluate(tree[1], get_cell)
    if kind == "math":
        return do_math(tree, get_cell)
    if kind == "call":
        return do_call(tree[1], tree[2], get_cell)
    raise FormulaError("a range can only be used inside a function")


def do_math(tree, get_cell):
    _, sign, left_tree, right_tree = tree
    left = evaluate(left_tree, get_cell)
    right = evaluate(right_tree, get_cell)
    if sign == "/":
        if right == 0:
            raise FormulaError("division by zero")
        return left / right
    return MATH[sign](left, right)


def do_call(name, arguments, get_cell):
    if name == "IF":
        test, yes, no = arguments
        return evaluate(yes if evaluate(test, get_cell) else no, get_cell)
    if name not in FUNCTIONS:
        raise FormulaError(f"unknown function {name}")
    values = []
    for argument in arguments:
        if argument[0] == "range":
            values.extend(get_cell(cell) for cell in cells_in_range(*argument[1:]))
        else:
            values.append(evaluate(argument, get_cell))
    return FUNCTIONS[name](values)


def cells_used(tree):
    """Return the names of all cells that a formula reads."""
    kind = tree[0]
    if kind == "cell":
        return {tree[1]}
    if kind == "range":
        return set(cells_in_range(tree[1], tree[2]))
    if kind == "call":
        return set().union(*(cells_used(part) for part in tree[2]))
    if kind in ("math", "negative"):
        parts = [part for part in tree[1:] if isinstance(part, tuple)]
        return set().union(*(cells_used(part) for part in parts))
    return set()
