# Refactor brief

1. Delete `shop/db.py`. Create `shop/store.py` with a class `Store` (no constructor arguments) holding `products`,
   `orders` and `next_id` as attributes. No module may keep mutable global state. Two stores must be fully independent.
2. Every public function in `catalog`, `orders`, `invoice` and `report` takes the store as its **first** argument.
   The other arguments keep their names, order and defaults.
3. Money is `decimal.Decimal` everywhere: stored prices, totals and revenue. Prices may be given as `str`, `int` or
   `Decimal`. A `float` price raises `TypeError`.
4. The discount rules are duplicated. Keep them only in `shop/pricing.py`, as `line_total(price, qty, coupon)`.
   It returns the discounted line amount rounded to cents, **half up** (`0.125` becomes `0.13`). `orders`, `invoice` and
   `report` must use it, directly or through `order_total`. An unknown coupon raises `ValueError` there too.
5. `place_order` documents "all or nothing" but is not: a failure in a later item, or an unknown coupon, leaves stock
   already deducted. Fix it. The same sku may appear in several items, and their quantities add up against the stock.
6. The output of `python3 -m shop` must stay byte-identical.
7. Update the existing tests to the new API and add tests for points 3, 4 and 5.
