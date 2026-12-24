"""Inventory rules and product data-structure helpers."""

from database import Database


CATEGORIES = ("Electronics", "Home", "Stationery", "Food", "Other")
PRODUCT_COLUMNS = (
    ("id", "ID", 55),
    ("name", "Product", 180),
    ("category", "Category", 110),
    ("price", "Price", 85),
    ("quantity", "Stock", 70),
    ("supplier", "Supplier", 150),
    ("min_stock", "Minimum", 75),
)


class Inventory:
    def __init__(self, database):
        self.database = database

    @staticmethod
    def _to_product(record):
        keys = ("id", "name", "category", "price", "quantity", "supplier", "min_stock")
        return dict(zip(keys, record))

    def all_products(self, sort_by="name"):
        products = [self._to_product(row) for row in self.database.list_products()]
        allowed = {"name", "category", "price", "quantity", "id"}
        if sort_by not in allowed:
            sort_by = "name"
        products.sort(key=lambda product: product[sort_by])
        return products

    def product_map(self):
        return {product["id"]: product for product in self.all_products()}

    def search(self, query):
        query = query.strip().casefold()
        if not query:
            return self.all_products()
        return [
            {
                "id": product["product_id"],
                "name": product["name"],
                "category": product["category"],
                "price": product["price"],
                "quantity": product["quantity"],
                "supplier": product["supplier"],
                "min_stock": product["min_stock"],
            }
            for product in self.database.search_products(query)
        ]

    def low_stock(self):
        return [product for product in self.all_products()
                if product["quantity"] <= product["min_stock"]]

    def category_summary(self):
        # Category totals are a dictionary of quantity and value.
        summary = {}
        for product in self.all_products():
            totals = summary.setdefault(product["category"], {"items": 0, "value": 0.0})
            totals["items"] += product["quantity"]
            totals["value"] += product["quantity"] * product["price"]
        return summary

    @staticmethod
    def validate(product):
        name = product["name"].strip()
        category = product["category"].strip()
        supplier = product["supplier"].strip()
        if not name or not category or not supplier:
            raise ValueError("Name, category, and supplier are required.")
        if product["price"] < 0:
            raise ValueError("Price cannot be negative.")
        if product["quantity"] < 0 or product["min_stock"] < 0:
            raise ValueError("Quantities cannot be negative.")
        return {
            "name": name, "category": category, "supplier": supplier,
            "price": product["price"], "quantity": product["quantity"],
            "min_stock": product["min_stock"],
        }

    def add(self, product):
        return self.database.add_product(self.validate(product))

    def update(self, product_id, product):
        return self.database.update_product(product_id, self.validate(product))

    def delete(self, product_id):
        return self.database.delete_product(product_id)

    def adjust_stock(self, product_id, change):
        if change == 0:
            raise ValueError("Enter a non-zero stock change.")
        return self.database.adjust_stock(product_id, change)
