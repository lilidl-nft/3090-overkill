"""In-memory database shared by the whole process."""
DB = {"products": {}, "orders": {}, "next_id": 1}


def reset():
    DB["products"].clear()
    DB["orders"].clear()
    DB["next_id"] = 1
