"""A small, closed grammar for retrospective XLSForm checks.

Expressions compile to tuples. None means unknown, including a missing answer,
a hidden dependency, a failed conversion or division by zero. No code execution.
"""

from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any


class ReplayError(ValueError):
    """A form or data issue a caller can correct."""


TOKEN = re.compile(
    r"""\s*(?:\$\{([A-Za-z_][\w.-]*)\}|([0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?|\.[0-9]+(?:[eE][+-]?[0-9]+)?)|"""
    r"""('[^']*'|"[^"]*")|([A-Za-z_][\w-]*)|(!=|<=|>=|[.=<>+*/(),-]))"""
)
PRIORITY = {
    "or": 1,
    "and": 2,
    "=": 3,
    "!=": 3,
    "<": 3,
    ">": 3,
    "<=": 3,
    ">=": 3,
    "+": 4,
    "-": 4,
    "*": 5,
    "div": 5,
    "mod": 5,
}
ARITY = {
    "true": 0,
    "false": 0,
    "if": 3,
    "not": 1,
    "selected": 2,
    "count-selected": 1,
    "number": 1,
    "string-length": 1,
    "coalesce": 2,
    "abs": 1,
    "floor": 1,
    "ceiling": 1,
}
Tree = tuple[Any, ...]


_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_MAX_NUMERATOR_BITS = 4096
_MAX_DENOMINATOR_BITS = 4096
_MAX_MAGNITUDE = 10**300


def number(value: Any) -> Fraction | None:
    """Parse bounded decimal/rational values exactly, never via binary float."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Fraction):
        x = value
    elif isinstance(value, (str, int, float, Decimal)):
        # Validate length before parsing; never expand an unbounded exponent.
        try:
            token = str(value).strip()
        except ValueError:
            return None
        if len(token) > 256 or not _DECIMAL.fullmatch(token):
            return None
        try:
            decimal = Decimal(token)
        except InvalidOperation:
            return None
        if (
            not decimal.is_finite()
            or len(decimal.as_tuple().digits) > 128
            or abs(decimal.as_tuple().exponent) > 500
            or (decimal and not -500 <= decimal.adjusted() <= 300)
        ):
            return None
        x = Fraction(decimal)
    else:
        return None
    if (
        x.numerator.bit_length() > _MAX_NUMERATOR_BITS
        or x.denominator.bit_length() > _MAX_DENOMINATOR_BITS
        or abs(x) > _MAX_MAGNITUDE
    ):
        return None
    return x


def report_number(value: Fraction) -> int | float:
    """JSON numeric presentation; reject unsafe magnitudes and integral rounding."""
    if value.denominator == 1 and abs(value.numerator) <= 2**53 - 1:
        return value.numerator
    result = float(value)
    if (
        not math.isfinite(result)
        or (value and not result)
        or abs(value) > 2**53 - 1
        # A fractional exact result must not be presented as an integer
        # (notably a proportion or bound spuriously equal to 100%).
        or (value.denominator != 1 and result.is_integer())
    ):
        raise ReplayError(
            "Aggregate is outside safe JSON numeric range; rescale inputs"
        )
    return result


def truth(value: Any) -> bool | None:
    if value is None:
        return None
    return bool(value)


def both(a: bool | None, b: bool | None) -> bool | None:
    if a is False or b is False:
        return False
    return None if a is None or b is None else True


class Parser:
    def __init__(self, source: str):
        self.tokens: list[Tree] = []
        self.index = 0
        pos = 0
        if len(source) > 2048:
            raise ReplayError("Rule exceeds 2048 characters")
        while pos < len(source):
            match = TOKEN.match(source, pos)
            if not match or len(self.tokens) >= 160:
                raise ReplayError(f"Unsupported rule syntax at character {pos + 1}")
            pos = match.end()
            ref, digits, quoted, word, op = match.groups()
            if ref:
                self.tokens.append(("ref", ref))
            elif digits:
                value = number(digits)
                if value is None:
                    raise ReplayError("Invalid numeric literal")
                self.tokens.append(("value", value))
            elif quoted:
                self.tokens.append(("value", quoted[1:-1]))
            else:
                self.tokens.append((op or word,))
        self.tokens.append(("$end",))

    @property
    def current(self) -> str:
        return self.tokens[self.index][0]

    def expect(self, kind: str) -> None:
        if self.current != kind:
            raise ReplayError(f"Expected {kind} at token {self.index + 1}")
        self.index += 1

    def expr(self, priority: int = 0) -> Tree:
        token = self.tokens[self.index]
        self.index += 1
        op = token[0]
        if len(token) == 2:
            left = token
        elif op == ".":
            left = ("ref", ".")
        elif op == "-":
            left = ("-", ("value", Fraction(0)), self.expr(6))
        elif op == "(":
            left = self.expr()
            self.expect(")")
        elif op in ARITY:
            self.expect("(")
            args = []
            for i in range(ARITY[op]):
                if i:
                    self.expect(",")
                args.append(self.expr())
            self.expect(")")
            left = (op, *args)
        else:
            raise ReplayError(f"Unsupported rule at token {self.index}")
        while PRIORITY.get(self.current, -1) >= priority:
            op = self.current
            self.index += 1
            left = (op, left, self.expr(PRIORITY[op] + 1))
        return left


def compile_rule(source: str, *, default=True) -> Tree:
    source = source.strip()
    if not source:
        return ("value", default)
    if source.lower() in {"yes", "true", "no", "false"}:
        return ("value", source.lower() in {"yes", "true"})
    parser = Parser(source)
    result = parser.expr()
    parser.expect("$end")
    return result


def refs(tree: Tree) -> set[str]:
    if tree[0] == "ref":
        return {tree[1]}
    return set().union(*(refs(t) for t in tree[1:] if isinstance(t, tuple)))


def evaluate(tree: Tree, env: dict, current=None):
    op, *args = tree
    if op == "value":
        return args[0]
    if op == "ref":
        return current if args[0] == "." else env.get(args[0])
    if op in {"true", "false"}:
        return op == "true"
    a = evaluate(args[0], env, current)
    if op == "if":
        return None if a is None else evaluate(args[1 if truth(a) else 2], env, current)
    if op == "not":
        return None if a is None else not truth(a)
    if op == "number":
        return number(a)
    if op in {"abs", "floor", "ceiling"}:
        x = number(a)
        if x is None:
            return None
        return number({"abs": abs, "floor": math.floor, "ceiling": math.ceil}[op](x))
    if op == "count-selected":
        return None if a is None else len(str(a).split())
    if op == "string-length":
        return None if a is None else len(str(a))
    b = evaluate(args[1], env, current)
    if op == "coalesce":
        return b if a is None or a == "" else a
    if op in {"and", "or"}:
        if op == "and":
            return both(truth(a), truth(b))
        if truth(a) or truth(b):
            return True
        return None if a is None or b is None else False
    if a is None or b is None:
        return None
    if op == "selected":
        return str(b) in str(a).split()
    if op in {"=", "!="} and isinstance(a, str) and isinstance(b, str):
        return (a == b) if op == "=" else (a != b)
    if op in {"=", "!="} and isinstance(a, bool) and isinstance(b, bool):
        return (a == b) if op == "=" else (a != b)
    x, y = number(a), number(b)
    if x is None or y is None:
        return None
    if op in {"=", "!=", ">", "<", "<=", ">="}:
        return {
            "=": x == y,
            "!=": x != y,
            ">": x > y,
            "<": x < y,
            "<=": x <= y,
            ">=": x >= y,
        }[op]
    if op in {"div", "mod"} and y == 0:
        return None
    if op == "+":
        return number(x + y)
    if op == "-":
        return number(x - y)
    if op == "*":
        return number(x * y)
    if op == "div":
        return number(x / y)
    if op == "mod":
        return number(x - int(x / y) * y)
    raise ReplayError("Unknown operator")
