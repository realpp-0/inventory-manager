"""JSON file storage helpers for users, products, and sales."""

import json
import os
from datetime import datetime


DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory_data.json")
EMPTY_DATA = {"users": [], "products": [], "sales": [], "sale_details": []}
SAMPLE_PRODUCTS = (
    ("Wireless Mouse", "Electronics", 24.99, 32, "Northstar Supply", 8),
    ("Notebook Set", "Stationery", 6.50, 45, "Paper Trail Co.", 10),
    ("Desk Lamp", "Home", 39.95, 12, "Bright Living", 4),
)


class DataStorageError(ValueError):
    """Raised when the JSON store is malformed or incomplete."""


class ProductInUseError(ValueError):
    """Raised when a product with recorded sales is about to be deleted."""


def _validate_data(data):
    if not isinstance(data, dict):
        raise DataStorageError("Inventory data must be a JSON object.")
    for collection in EMPTY_DATA:
        if collection not in data or not isinstance(data[collection], list):
            raise DataStorageError(
                f"Inventory data is missing the '{collection}' list. "
                "The file was not changed."
            )
        if any(not isinstance(record, dict) for record in data[collection]):
            raise DataStorageError(
                f"Every record in '{collection}' must be a JSON object."
            )
    return data


def load_data(path=DATA_FILE):
    """Read and validate the JSON store without replacing malformed contents."""
    try:
        with open(path, "r", encoding="utf-8") as data_file:
            data = json.load(data_file)
    except json.JSONDecodeError as error:
        raise DataStorageError(
            f"Could not read {path}: invalid JSON at line {error.lineno}, "
            f"column {error.colno}. The file was not changed."
        ) from error
    except OSError:
        raise
    return _validate_data(data)


def save_data(data, path=DATA_FILE):
    """Save data via a temporary file so a failed write preserves the old file."""
    _validate_data(data)
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    temporary_path = path + ".tmp"
    try:
        with open(temporary_path, "w", encoding="utf-8") as data_file:
            json.dump(data, data_file, indent=2, ensure_ascii=False)
            data_file.write("\n")
        os.replace(temporary_path, path)
    except (OSError, TypeError, ValueError):
        try:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
        except OSError:
            pass
        raise


def initialize_data(path=DATA_FILE):
    """Create the initial empty store when missing; validate it when present."""
    if os.path.exists(path):
        return load_data(path)
    save_data({key: list(value) for key, value in EMPTY_DATA.items()}, path)
    return load_data(path)


class Database:
    """Small storage API retained for the existing authentication/inventory GUI."""

    def __init__(self, path=DATA_FILE):
        self.path = os.fspath(path)
        initialize_data(self.path)
        if os.path.abspath(self.path) == os.path.abspath(DATA_FILE):
            data = self.load_data()
            if not data["products"]:
                for product_id, product in enumerate(SAMPLE_PRODUCTS, start=1):
                    data["products"].append({
                        "product_id": product_id,
                        "name": product[0],
                        "category": product[1],
                        "price": product[2],
                        "quantity": product[3],
                        "supplier": product[4],
                        "min_stock": product[5],
                    })
                self.save_data(data)

    def load_data(self):
        return load_data(self.path)

    def save_data(self, data):
        save_data(data, self.path)

    @staticmethod
    def _next_id(records, key):
        return max((record.get(key, 0) for record in records), default=0) + 1

    def create_user(self, username, password_hash):
        data = self.load_data()
        if any(user["username"].casefold() == username.casefold()
               for user in data["users"]):
            raise ValueError("That username is already in use.")
        user = {
            "user_id": self._next_id(data["users"], "user_id"),
            "username": username,
            "password_hash": password_hash,
        }
        data["users"].append(user)
        self.save_data(data)
        return user["user_id"]

    def get_user(self, username):
        username = username.casefold()
        for user in self.load_data()["users"]:
            if user["username"].casefold() == username:
                return dict(user)
        return None

    def list_products(self):
        products = self.load_data()["products"]
        products.sort(key=lambda product: product["product_id"])
        return [
            (product["product_id"], product["name"], product["category"],
             product["price"], product["quantity"], product["supplier"],
             product["min_stock"])
            for product in products
        ]

    def get_product(self, product_id):
        for product in self.load_data()["products"]:
            if product["product_id"] == product_id:
                return (
                    product["product_id"], product["name"], product["category"],
                    product["price"], product["quantity"], product["supplier"],
                    product["min_stock"],
                )
        return None

    def add_product(self, product):
        data = self.load_data()
        product_id = self._next_id(data["products"], "product_id")
        data["products"].append({
            "product_id": product_id,
            "name": product["name"],
            "category": product["category"],
            "price": product["price"],
            "quantity": product["quantity"],
            "supplier": product["supplier"],
            "min_stock": product["min_stock"],
        })
        self.save_data(data)
        return product_id

    def update_product(self, product_id, product):
        data = self.load_data()
        for stored_product in data["products"]:
            if stored_product["product_id"] == product_id:
                stored_product.update(product)
                self.save_data(data)
                return True
        return False

    def delete_product(self, product_id):
        data = self.load_data()
        if any(detail["product_id"] == product_id for detail in data["sale_details"]):
            raise ProductInUseError(
                "This product has sales history and cannot be deleted. "
                "Set its stock to zero instead."
            )
        original_count = len(data["products"])
        data["products"] = [
            product for product in data["products"]
            if product["product_id"] != product_id
        ]
        if len(data["products"]) == original_count:
            return False
        self.save_data(data)
        return True

    def search_products(self, query):
        query = str(query).strip().casefold()
        matches = []
        for product in self.load_data()["products"]:
            if (not query or query in str(product["product_id"])
                    or query in product["name"].casefold()):
                matches.append(dict(product))
        return matches

    def adjust_stock(self, product_id, change):
        data = self.load_data()
        for product in data["products"]:
            if product["product_id"] == product_id:
                new_quantity = product["quantity"] + change
                if new_quantity < 0:
                    return False
                product["quantity"] = new_quantity
                self.save_data(data)
                return True
        return False

    def inventory_stats(self):
        products = self.load_data()["products"]
        return (
            len(products),
            sum(product["quantity"] for product in products),
            sum(product["quantity"] <= product["min_stock"] for product in products),
            sum(product["price"] * product["quantity"] for product in products),
        )

    def save_sale(self, user_id, entries):
        """Validate all sale lines, then persist stock and sales as one file update."""
        data = self.load_data()
        if not any(user["user_id"] == user_id for user in data["users"]):
            raise ValueError("The selected user does not exist.")

        product_map = {
            product["product_id"]: product for product in data["products"]
        }
        normalized_entries = []
        seen_ids = set()
        for product_id, quantity, price in entries:
            if product_id in seen_ids:
                raise ValueError("A product can only appear once in a sale.")
            seen_ids.add(product_id)
            product = product_map.get(product_id)
            if product is None or not isinstance(quantity, int) or quantity <= 0:
                raise ValueError("A sale contains an invalid product or quantity.")
            if quantity > product["quantity"]:
                raise ValueError("A product no longer has enough stock.")
            # Use the current stored price, not a stale value from the cart.
            normalized_entries.append((product, quantity, product["price"]))

        total = sum(quantity * price for _, quantity, price in normalized_entries)
        sale_id = self._next_id(data["sales"], "sale_id")
        data["sales"].append({
            "sale_id": sale_id,
            "sold_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "total_amount": total,
            "user_id": user_id,
        })
        for product, quantity, price in normalized_entries:
            product["quantity"] -= quantity
            data["sale_details"].append({
                "sale_id": sale_id,
                "product_id": product["product_id"],
                "quantity_sold": quantity,
                "price_per_unit": price,
            })
        self.save_data(data)
        return sale_id, total

    def sales_history(self):
        data = self.load_data()
        details_by_sale = {}
        for detail in data["sale_details"]:
            details_by_sale.setdefault(detail["sale_id"], []).append(dict(detail))
        return [
            {**sale, "details": details_by_sale.get(sale["sale_id"], [])}
            for sale in data["sales"]
        ]

    def get_sales_history(self):
        return self.sales_history()
