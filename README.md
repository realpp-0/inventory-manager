# Inventory Management System

The application uses Python 3, Tkinter, and JSON file storage. No database server
or third-party package is required.

## Run

```bash
python3 main.py
```

Tkinter must be available in your Python installation. On Linux, install the
`python3-tk` package if needed.

The first run creates `inventory_data.json` beside `main.py`, with sample products
and an empty sales history. The login screen also creates the demo account:

- Username: `admin`
- Password: `Admin123!`

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not plaintext.
Registration, product changes, stock adjustments, and sales are saved
automatically after each successful operation.

## Modules

- `main.py` starts the application.
- `gui.py` contains the Tkinter login, dashboard, inventory, stock, and billing screens.
- `database.py` initializes and reads/writes `inventory_data.json`.
- `authentication.py` handles password hashing and user verification.
- `inventory.py` implements inventory lists, dictionaries, sorting, searching,
  validation, stock checks, and category summaries.
- `billing.py` manages the temporary shopping cart and checkout.
- `tests/test_inventory_system.py` covers authentication, CRUD, stock, sales,
  persistence, and malformed JSON handling.

## JSON storage

The data file contains `users`, `products`, `sales`, and `sale_details` lists.
JSON updates are written to a temporary file and replaced only after a successful
write. Corrupted JSON is reported rather than silently overwritten.
