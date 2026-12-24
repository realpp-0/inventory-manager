"""Temporary cart logic and sales processing."""


class ShoppingCart:
    """A dictionary keyed by product ID keeps each cart line unique."""

    def __init__(self):
        self.items = {}

    def add(self, product, quantity):
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        product_id = product["id"]
        existing = self.items.get(product_id, {}).get("quantity", 0)
        if existing + quantity > product["quantity"]:
            raise ValueError("Requested quantity exceeds available stock.")
        self.items[product_id] = {
            "product": product,
            "quantity": existing + quantity,
            "unit_price": product["price"],
        }

    def remove(self, product_id):
        self.items.pop(product_id, None)

    def clear(self):
        self.items.clear()

    def lines(self):
        # Tuples provide fixed, immutable sale-entry records.
        return [
            (product_id, item["quantity"], item["unit_price"])
            for product_id, item in self.items.items()
        ]

    def total(self):
        return sum(item["quantity"] * item["unit_price"]
                   for item in self.items.values())

    def display_rows(self):
        return [
            (product_id, item["product"]["name"], item["quantity"],
             item["unit_price"], item["quantity"] * item["unit_price"])
            for product_id, item in self.items.items()
        ]


def checkout(database, user_id, cart):
    if not cart.items:
        raise ValueError("The shopping cart is empty.")
    sale = database.save_sale(user_id, cart.lines())
    cart.clear()
    return sale
