import os
import tempfile
import unittest
import json

from authentication import Authenticator, verify_password
from billing import ShoppingCart, checkout
from database import (
    Database,
    DataStorageError,
    initialize_data,
)
from inventory import Inventory


class InventorySystemTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_path = os.path.join(self.temp_dir.name, "inventory_data.json")
        self.database = Database(self.data_path)
        self.inventory = Inventory(self.database)
        self.auth = Authenticator(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_hash_and_registration(self):
        self.auth.register("sample-user", "strong-pass-1")
        record = self.database.get_user("sample-user")
        self.assertNotEqual(record["password_hash"], "strong-pass-1")
        self.assertTrue(verify_password("strong-pass-1", record["password_hash"]))
        self.assertIsNone(self.auth.login("sample-user", "incorrect"))
        self.assertEqual(self.auth.login("sample-user", "strong-pass-1")["username"],
                         "sample-user")
        with self.assertRaisesRegex(ValueError, "already in use"):
            self.auth.register("SAMPLE-USER", "another-pass")

    def test_product_search_sort_and_stock_validation(self):
        product_id = self.inventory.add({
            "name": "Blue Pen", "category": "Stationery", "price": 1.25,
            "quantity": 5, "supplier": "Pen House", "min_stock": 2,
        })
        self.assertEqual(self.inventory.search(str(product_id))[0]["name"], "Blue Pen")
        self.assertEqual(self.inventory.search("blue")[0]["id"], product_id)
        self.assertEqual(self.inventory.low_stock(), [])
        self.assertFalse(self.inventory.adjust_stock(product_id, -6))
        self.assertTrue(self.inventory.adjust_stock(product_id, -3))
        self.assertEqual(self.inventory.low_stock()[0]["quantity"], 2)

    def test_product_update_delete_and_persistence(self):
        product_id = self.inventory.add({
            "name": "Blue Pen",
            "category": "Stationery",
            "price": 1.25,
            "quantity": 5,
            "supplier": "Pen House",
            "min_stock": 2,
        })
        self.assertTrue(self.inventory.update(product_id, {
            "name": "Blue Pencil",
            "category": "Stationery",
            "price": 2.00,
            "quantity": 7,
            "supplier": "Pencil House",
            "min_stock": 3,
        }))
        reopened = Database(self.data_path)
        reopened_inventory = Inventory(reopened)
        self.assertEqual(reopened_inventory.search("pencil")[0]["quantity"], 7)
        self.assertTrue(reopened_inventory.delete(product_id))
        self.assertEqual(reopened_inventory.search("pencil"), [])

    def test_sale_deducts_stock_and_rejects_insufficient_stock_atomically(self):
        self.auth.register("cashier", "strong-pass-2")
        user = self.auth.login("cashier", "strong-pass-2")
        product_id = self.inventory.add({
            "name": "Desk Lamp",
            "category": "Home",
            "price": 12.50,
            "quantity": 5,
            "supplier": "Lamp Co.",
            "min_stock": 1,
        })
        product = self.inventory.product_map()[product_id]
        cart = ShoppingCart()
        cart.add(product, 2)
        sale_id, total = checkout(self.database, user["user_id"], cart)
        self.assertGreater(sale_id, 0)
        self.assertEqual(total, product["price"] * 2)
        self.assertFalse(cart.items)
        updated = self.inventory.product_map()[product["id"]]
        self.assertEqual(updated["quantity"], product["quantity"] - 2)

        with self.assertRaises(ValueError):
            cart.add(updated, updated["quantity"] + 1)

        with self.assertRaises(ValueError):
            self.database.save_sale(
                user["user_id"],
                [(updated["id"], 4, updated["price"])],
            )
        self.assertEqual(self.inventory.product_map()[product["id"]]["quantity"],
                         updated["quantity"])
        history = self.database.sales_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["details"][0]["quantity_sold"], 2)
        self.assertEqual(len(Database(self.data_path).sales_history()), 1)

    def test_initialization_and_corrupt_file_handling(self):
        path = os.path.join(self.temp_dir.name, "fresh.json")
        expected = {
            "users": [],
            "products": [],
            "sales": [],
            "sale_details": [],
        }
        self.assertEqual(initialize_data(path), expected)
        with open(path, "r", encoding="utf-8") as data_file:
            self.assertEqual(json.load(data_file), expected)

        with open(path, "w", encoding="utf-8") as data_file:
            data_file.write("{broken")
        with self.assertRaises(DataStorageError):
            initialize_data(path)
        with open(path, "r", encoding="utf-8") as data_file:
            self.assertEqual(data_file.read(), "{broken")


if __name__ == "__main__":
    unittest.main()
