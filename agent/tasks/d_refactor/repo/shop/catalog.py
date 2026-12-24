from shop.db import DB


def add_product(sku, name, price, stock):
    if sku in DB["products"]:
        raise ValueError(f"duplicate sku {sku}")
    if price < 0 or stock < 0:
        raise ValueError("negative price or stock")
    DB["products"][sku] = {"sku": sku, "name": name, "price": float(price), "stock": stock}


def get_product(sku):
    try:
        return DB["products"][sku]
    except KeyError:
        raise LookupError(f"unknown sku {sku}") from None


def set_price(sku, price):
    if price < 0:
        raise ValueError("negative price or stock")
    get_product(sku)["price"] = float(price)
