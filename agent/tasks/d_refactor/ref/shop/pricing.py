from decimal import ROUND_HALF_UP, Decimal

COUPONS = (None, "TEN", "BULK")


def to_money(value):
    if isinstance(value, float) or not isinstance(value, (str, int, Decimal)):
        raise TypeError("price must be str, int or Decimal")
    return Decimal(value)


def check_coupon(coupon):
    if coupon not in COUPONS:
        raise ValueError(f"unknown coupon {coupon}")


def line_total(price, qty, coupon):
    check_coupon(coupon)
    amount = to_money(price) * qty
    if coupon == "TEN":
        amount *= Decimal("0.9")
    elif coupon == "BULK" and qty >= 10:
        amount *= Decimal("0.8")
    return amount.quantize(Decimal("0.01"), ROUND_HALF_UP)
