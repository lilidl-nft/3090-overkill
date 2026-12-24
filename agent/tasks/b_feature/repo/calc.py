"""Tiny expression evaluator: numbers, variables, + - * /, unary minus, parentheses."""
import re

TOKEN = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)|([A-Za-z_]\w*)|(.))")


class CalcError(ValueError):
    """Raised for syntax and name errors. ``pos`` is the 0-based offset in the source."""

    def __init__(self, message, pos):
        super().__init__(f"{message} at {pos}")
        self.pos = pos


def tokenize(src):
    tokens, i, end = [], 0, len(src.rstrip())
    while i < end:
        m = TOKEN.match(src, i)
        num, name, op = m.groups()
        start = m.end() - len(m.group(m.lastindex))
        if num is not None:
            tokens.append(("num", float(num) if "." in num else int(num), start))
        elif name is not None:
            tokens.append(("name", name, start))
        elif op in "+-*/()":
            tokens.append(("op", op, start))
        else:
            raise CalcError(f"unexpected character {op!r}", start)
        i = m.end()
    tokens.append(("end", None, len(src)))
    return tokens


class Parser:
    def __init__(self, src, env):
        self.toks, self.i, self.env = tokenize(src), 0, env

    def peek(self):
        return self.toks[self.i]

    def next(self):
        tok = self.toks[self.i]
        self.i += 1
        return tok

    def accept(self, *ops):
        kind, value, _ = self.peek()
        if kind == "op" and value in ops:
            self.i += 1
            return value
        return None

    def expect(self, op):
        if not self.accept(op):
            raise CalcError(f"expected {op!r}", self.peek()[2])

    def parse(self):
        value = self.sum()
        if self.peek()[0] != "end":
            raise CalcError("unexpected token", self.peek()[2])
        return value

    def sum(self):
        value = self.term()
        while op := self.accept("+", "-"):
            rhs = self.term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def term(self):
        value = self.unary()
        while op := self.accept("*", "/"):
            rhs = self.unary()
            value = value * rhs if op == "*" else value / rhs
        return value

    def unary(self):
        if self.accept("-"):
            return -self.unary()
        return self.atom()

    def atom(self):
        kind, value, pos = self.next()
        if kind == "num":
            return value
        if kind == "name":
            if value not in self.env:
                raise CalcError(f"unknown name {value!r}", pos)
            return self.env[value]
        if (kind, value) == ("op", "("):
            inner = self.sum()
            self.expect(")")
            return inner
        raise CalcError("unexpected token", pos)


def evaluate(src, env=None):
    return Parser(src, env or {}).parse()
