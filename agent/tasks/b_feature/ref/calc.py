"""Tiny expression evaluator: numbers, variables, + - * /, unary minus, parentheses."""
import re

TOKEN = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)|([A-Za-z_]\w*)|(\*\*|<=|>=|==|!=|.))")

OPS = {"+","-","*","/","(",")","**","<","<=",">",">=","==","!=","?",":",","}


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
        elif op in OPS:
            tokens.append(("op", op, start))
        else:
            raise CalcError(f"unexpected character {op!r}", start)
        i = m.end()
    tokens.append(("end", None, len(src)))
    return tokens


import operator as _o
CMP = {"<": _o.lt, "<=": _o.le, ">": _o.gt, ">=": _o.ge, "==": _o.eq, "!=": _o.ne}
BIN = {"+": _o.add, "-": _o.sub, "*": _o.mul, "/": _o.truediv, "**": _o.pow}
FUNCS = {"min": (min, 1, None), "max": (max, 1, None), "abs": (abs, 1, 1), "round": (round, 1, 2)}


class Parser:
    def __init__(self, src, env):
        self.toks, self.i, self.env = tokenize(src), 0, env

    def peek(self): return self.toks[self.i]

    def accept(self, *ops):
        kind, value, _ = self.peek()
        if kind == "op" and value in ops:
            self.i += 1
            return value

    def expect(self, op):
        if not self.accept(op): raise CalcError(f"expected {op!r}", self.peek()[2])

    def parse(self):
        node = self.cond()
        if self.peek()[0] != "end": raise CalcError("unexpected token", self.peek()[2])
        return node()

    def cond(self):
        c = self.compare()
        if not self.accept("?"): return c
        a = self.cond(); self.expect(":"); b = self.cond()
        return lambda: a() if c() else b()

    def compare(self):
        first, rest = self.binary(0), []
        while op := self.accept(*CMP): rest.append((CMP[op], self.binary(0)))
        if not rest: return first
        def run():
            left = first()
            for f, node in rest:
                right = node()
                if not f(left, right): return False
                left = right
            return True
        return run

    def binary(self, level):
        sub = self.unary if level else lambda: self.binary(1)
        node = sub()
        while op := self.accept(*("*", "/") if level else ("+", "-")):
            node = (lambda f, l, r: lambda: f(l(), r()))(BIN[op], node, sub())
        return node

    def unary(self):
        if self.accept("-"):
            n = self.unary(); return lambda: -n()
        base = self.atom()
        if self.accept("**"):
            e = self.unary(); return lambda: base() ** e()
        return base

    def atom(self):
        kind, value, pos = self.peek()
        if kind == "end": raise CalcError("unexpected end", pos)
        self.i += 1
        if kind == "num": return lambda: value
        if kind == "name":
            if self.accept("("):
                args = []
                if not self.accept(")"):
                    args.append(self.cond())
                    while self.accept(","): args.append(self.cond())
                    self.expect(")")
                return lambda: self.call(value, args, pos)
            return lambda: self.name(value, pos)
        if value == "(":
            n = self.cond(); self.expect(")"); return n
        raise CalcError("unexpected token", pos)

    def name(self, value, pos):
        if value not in self.env: raise CalcError(f"unknown name {value!r}", pos)
        return self.env[value]

    def call(self, name, args, pos):
        if name not in FUNCS: raise CalcError(f"unknown function {name!r}", pos)
        f, lo, hi = FUNCS[name]
        if len(args) < lo or (hi and len(args) > hi): raise CalcError("wrong number of arguments", pos)
        vals = [a() for a in args]
        return f(vals) if name in ("min", "max") else f(*vals)


def evaluate(src, env=None):
    return Parser(src, env or {}).parse()
