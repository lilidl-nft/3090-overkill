# Calc v2

Extend `calc.py`. Everything that works today must keep working, including `CalcError.pos`.

1. **Power** `a ** b`: right-associative. Binds tighter than a unary minus on its left and looser than a
   unary minus on its right, like Python: `-2 ** 2 == -4`, `2 ** -1 == 0.5`, `2 ** 3 ** 2 == 512`.
2. **Comparisons** `< <= > >= == !=`: lower precedence than `+ -`. They yield `True` / `False` and chain like
   Python: `1 < x <= 5` means `1 < x and x <= 5`.
3. **Conditional** `cond ? a : b`: lowest precedence, right-associative (`c1 ? 1 : c2 ? 2 : 3`).
   **Only the selected branch is evaluated**: `x == 0 ? 0 : 10 / x` must work for `x = 0`, and an unknown name
   or a division by zero in the branch that is not selected must not raise. Syntax errors in either branch always raise.
4. **Calls** `min(a, ...)`, `max(a, ...)`, `abs(a)`, `round(a)` / `round(a, n)`. Arguments are full expressions.
   - A wrong number of arguments raises `CalcError` with `pos` at the function name. `min` and `max` need at least one.
   - An unknown function raises `CalcError` with `pos` at the name.
   - Functions live apart from variables: with `{"min": 7}`, `min` is 7 and `min(min, 3)` is 3.
   - A trailing comma is a syntax error.
5. Any unfinished expression raises `CalcError`, never `IndexError`.
