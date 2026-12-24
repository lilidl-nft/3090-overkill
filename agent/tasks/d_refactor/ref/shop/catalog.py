from shop.pricing import to_money


def add_product(store, sku, name, price, stock):
    price = to_money(price)
    if sku in store.products:
        raise ValueError(f"duplicate sku {sku}")
    if price < 0 or stock < 0:
        raise ValueError("negative price or stock")
    store.products[sku] = {"sku": sku, "name": name, "price": price, "stock": stock}


def get_product(store, sku):
    try:
        return store.products[sku]
    except KeyError:
        raise LookupError(f"unknown sku {sku}") from None


def set_price(store, sku, price):
    price = to_money(price)
    if price < 0:
        raise ValueError("negative price or stock")
    get_product(store, sku)["price"] = price
