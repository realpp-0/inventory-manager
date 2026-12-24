"""Tkinter user interface for the inventory management system."""

import tkinter as tk
from tkinter import messagebox, ttk

from billing import ShoppingCart, checkout
from database import Database, DataStorageError, ProductInUseError
from inventory import CATEGORIES, PRODUCT_COLUMNS, Inventory
from authentication import Authenticator


NAVY = "#111827"
PANEL = "#1f2937"
ACCENT = "#22d3ee"
TEXT = "#f3f4f6"
MUTED = "#9ca3af"


class InventoryApp(tk.Tk):
    def __init__(self, database=None):
        super().__init__()
        self.title("Northstar | Inventory Manager")
        self.geometry("1180x740")
        self.minsize(900, 600)
        self.configure(bg=NAVY)
        self.db = database or Database()
        self.auth = Authenticator(self.db)
        self.auth.ensure_demo_user()
        self.inventory = Inventory(self.db)
        self.user = None
        self.page = None
        self._style()
        self.show_login()

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, foreground=TEXT,
                        fieldbackground=PANEL, rowheight=29, borderwidth=0)
        style.configure("Treeview.Heading", background="#374151",
                        foreground=TEXT, font=("TkDefaultFont", 10, "bold"))
        style.map("Treeview", background=[("selected", "#155e75")])
        style.configure("TCombobox", fieldbackground=PANEL, foreground=TEXT)

    def clear(self):
        if self.page:
            self.page.destroy()
        self.page = tk.Frame(self, bg=NAVY)
        self.page.pack(fill="both", expand=True)

    def label(self, parent, text, size=11, color=TEXT, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("TkDefaultFont", size, "bold" if bold else "normal"))

    def button(self, parent, text, command, secondary=False):
        return tk.Button(
            parent, text=text, command=command, bg="#374151" if secondary else ACCENT,
            fg=TEXT if secondary else NAVY, activebackground="#67e8f9",
            activeforeground=NAVY, relief="flat", padx=14, pady=8,
            font=("TkDefaultFont", 10, "bold"), cursor="hand2",
        )

    def entry(self, parent, variable=None, show=None):
        return tk.Entry(parent, textvariable=variable, show=show, bg=PANEL,
                        fg=TEXT, insertbackground=TEXT, relief="flat",
                        font=("TkDefaultFont", 11))

    def show_login(self):
        self.clear()
        card = tk.Frame(self.page, bg=PANEL, padx=38, pady=34)
        card.place(relx=.5, rely=.5, anchor="center", width=380)
        self.label(card, "NORTHSTAR", 22, ACCENT, True).pack(pady=(0, 4))
        self.label(card, "Inventory Management", 11, MUTED).pack(pady=(0, 24))
        self.login_name = tk.StringVar()
        self.login_password = tk.StringVar()
        self.label(card, "Username").pack(anchor="w", pady=(0, 5))
        self.entry(card, self.login_name).pack(fill="x", ipady=8, pady=(0, 14))
        self.label(card, "Password").pack(anchor="w", pady=(0, 5))
        self.entry(card, self.login_password, "*").pack(fill="x", ipady=8, pady=(0, 20))
        self.button(card, "Log in", self.login).pack(fill="x", ipady=2)
        self.button(card, "Create account", self.show_register, True).pack(fill="x", pady=9)
        self.button(card, "Exit", self.destroy, True).pack(fill="x")
        self.label(card, "Demo: admin / Admin123!", 9, MUTED).pack(pady=(18, 0))

    def login(self):
        try:
            user = self.auth.login(self.login_name.get(), self.login_password.get())
        except (DataStorageError, OSError) as error:
            messagebox.showerror("Storage error", str(error))
            return
        if user is None:
            messagebox.showerror("Login failed", "Incorrect username or password.")
            return
        self.user = user
        self.show_dashboard()

    def show_register(self):
        self.clear()
        card = tk.Frame(self.page, bg=PANEL, padx=38, pady=30)
        card.place(relx=.5, rely=.5, anchor="center", width=410)
        self.label(card, "Create account", 20, ACCENT, True).pack(pady=(0, 20))
        self.register_name = tk.StringVar()
        self.register_password = tk.StringVar()
        self.register_confirm = tk.StringVar()
        for caption, variable, hidden in (
            ("Username (3-40 characters)", self.register_name, None),
            ("Password (at least 8 characters)", self.register_password, "*"),
            ("Confirm password", self.register_confirm, "*"),
        ):
            self.label(card, caption).pack(anchor="w", pady=(8, 4))
            self.entry(card, variable, hidden).pack(fill="x", ipady=8)
        self.button(card, "Register", self.register).pack(fill="x", pady=(20, 8))
        self.button(card, "Back to login", self.show_login, True).pack(fill="x")

    def register(self):
        if self.register_password.get() != self.register_confirm.get():
            messagebox.showerror("Registration failed", "Passwords do not match.")
            return
        try:
            self.auth.register(self.register_name.get(), self.register_password.get())
        except ValueError as error:
            messagebox.showerror("Registration failed", str(error))
        except (DataStorageError, OSError) as error:
            messagebox.showerror("Storage error", str(error))
        else:
            messagebox.showinfo("Account created", "You can now log in.")
            self.show_login()

    def show_dashboard(self):
        self.clear()
        sidebar = tk.Frame(self.page, bg="#0b1220", width=205, padx=14, pady=18)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self.label(sidebar, "NORTHSTAR", 17, ACCENT, True).pack(anchor="w", pady=(2, 24))
        self.label(sidebar, self.user["username"], 10, MUTED).pack(anchor="w", pady=(0, 16))
        for title, action in (
            ("Overview", self.show_overview),
            ("View / Search Inventory", self.show_inventory),
            ("Add New Product", self.show_add_product),
            ("Stock Management", self.show_stock),
            ("Sales / Billing", self.show_billing),
        ):
            tk.Button(sidebar, text=title, command=action, anchor="w", bg="#0b1220",
                      fg=TEXT, activebackground=PANEL, activeforeground=ACCENT,
                      relief="flat", padx=9, pady=11).pack(fill="x")
        self.button(sidebar, "Logout", self.logout, True).pack(side="bottom", fill="x")
        self.content = tk.Frame(self.page, bg=NAVY, padx=26, pady=22)
        self.content.pack(side="left", fill="both", expand=True)
        self.show_overview()

    def logout(self):
        self.user = None
        self.show_login()

    def clear_content(self, title, subtitle=""):
        for child in self.content.winfo_children():
            child.destroy()
        self.label(self.content, title, 22, TEXT, True).pack(anchor="w")
        if subtitle:
            self.label(self.content, subtitle, 10, MUTED).pack(anchor="w", pady=(4, 16))

    def show_overview(self):
        self.clear_content("Dashboard", "Inventory overview and low-stock alerts")
        stats = self.db.inventory_stats()
        labels = ("Products", "Units in stock", "Low-stock items", "Inventory value")
        values = (stats[0], stats[1], stats[2], f"${stats[3]:,.2f}")
        cards = tk.Frame(self.content, bg=NAVY)
        cards.pack(fill="x", pady=(12, 24))
        for title, value in zip(labels, values):
            card = tk.Frame(cards, bg=PANEL, padx=16, pady=18)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            self.label(card, title, 10, MUTED).pack(anchor="w")
            self.label(card, str(value), 21, ACCENT, True).pack(anchor="w", pady=(8, 0))
        self.label(self.content, "Low stock", 15, TEXT, True).pack(anchor="w", pady=(0, 10))
        products = self.inventory.low_stock()
        if products:
            self.make_table(self.content, PRODUCT_COLUMNS, products, height=8)
        else:
            self.label(self.content, "All products are above their minimum stock levels.",
                       11, MUTED).pack(anchor="w")
        summary = self.inventory.category_summary()
        self.label(self.content, "Category summary", 15, TEXT, True).pack(anchor="w", pady=(20, 8))
        summary_text = "   ".join(
            f"{category}: {data['items']} units · ${data['value']:,.2f}"
            for category, data in summary.items()
        ) or "No products yet"
        self.label(self.content, summary_text, 10, MUTED).pack(anchor="w")

    def make_table(self, parent, columns, products, height=14, select=False):
        frame = tk.Frame(parent, bg=NAVY)
        frame.pack(fill="both", expand=True)
        keys = [column[0] for column in columns]
        tree = ttk.Treeview(frame, columns=keys, show="headings", height=height,
                            selectmode="browse" if select else "extended")
        for key, heading, width in columns:
            tree.heading(key, text=heading)
            tree.column(key, width=width, minwidth=48, anchor="w",
                        stretch=(key in ("name", "supplier")))
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        for product in products:
            values = [product[key] for key in keys]
            if "price" in keys:
                values[keys.index("price")] = f"${product['price']:.2f}"
            tree.insert("", "end", iid=str(product["id"]), values=values)
        return tree

    def show_inventory(self):
        self.clear_content("Inventory", "Search products by ID or name; select a row to update or remove it.")
        toolbar = tk.Frame(self.content, bg=NAVY)
        toolbar.pack(fill="x", pady=(0, 12))
        query = tk.StringVar()
        self.entry(toolbar, query).pack(side="left", fill="x", expand=True, ipady=7)
        sort = tk.StringVar(value="name")
        ttk.Combobox(toolbar, textvariable=sort, values=("name", "category", "price",
                         "quantity", "id"), state="readonly", width=12).pack(side="left", padx=8)
        tree_holder = tk.Frame(self.content, bg=NAVY)
        tree_holder.pack(fill="both", expand=True)

        def render(*_):
            for child in tree_holder.winfo_children():
                child.destroy()
            products = self.inventory.search(query.get())
            products.sort(key=lambda item: item[sort.get()])
            self.make_table(tree_holder, PRODUCT_COLUMNS, products)
            if not products:
                self.label(tree_holder, "No matching products found.", 10, MUTED).pack(anchor="w")

        query.trace_add("write", render)
        sort.trace_add("write", render)
        render()
        actions = tk.Frame(self.content, bg=NAVY)
        actions.pack(fill="x", pady=(12, 0))
        self.button(actions, "Update selected", lambda: self.edit_selected(tree_holder), True).pack(side="left")
        self.button(actions, "Remove selected", lambda: self.remove_selected(tree_holder), True).pack(side="left", padx=8)

    def _selected_product_id(self, holder):
        pending = list(holder.winfo_children())
        while pending:
            child = pending.pop()
            if isinstance(child, ttk.Treeview):
                selected = child.selection()
                return int(selected[0]) if selected else None
            pending.extend(child.winfo_children())
        return None

    def edit_selected(self, holder):
        product_id = self._selected_product_id(holder)
        if product_id is None:
            messagebox.showwarning("Select a product", "Choose a product first.")
            return
        product = self.inventory.product_map()[product_id]
        self.product_form("Update product", product, lambda data: self._update_product(product_id, data))

    def _update_product(self, product_id, data):
        self.inventory.update(product_id, data)
        self.show_inventory()
        messagebox.showinfo("Updated", "Product details were updated.")

    def remove_selected(self, holder):
        product_id = self._selected_product_id(holder)
        if product_id is None:
            messagebox.showwarning("Select a product", "Choose a product first.")
        elif messagebox.askyesno("Remove product", "Permanently remove this product?"):
            try:
                if not self.inventory.delete(product_id):
                    messagebox.showerror("Not removed", "The product no longer exists.")
                else:
                    self.show_inventory()
            except ProductInUseError as error:
                messagebox.showerror(
                    "Cannot remove product",
                    str(error),
                )
            except (DataStorageError, OSError) as error:
                messagebox.showerror("Storage error", str(error))

    def show_add_product(self):
        self.clear_content("Add new product", "Product IDs are generated automatically.")
        self.product_form("New product", None, self._add_product, self.content)

    def _add_product(self, data):
        product_id = self.inventory.add(data)
        self.show_inventory()
        messagebox.showinfo("Product added", f"Product #{product_id} was added.")

    def product_form(self, title, product, save, parent=None):
        parent = parent or self.content
        form = tk.Frame(parent, bg=PANEL, padx=22, pady=20)
        form.pack(anchor="nw", fill="x", pady=12)
        self.label(form, title, 15, ACCENT, True).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        fields = (
            ("name", "Product name"), ("category", "Category"),
            ("price", "Price"), ("quantity", "Quantity"),
            ("supplier", "Supplier"), ("min_stock", "Minimum stock"),
        )
        variables = {}
        for index, (key, caption) in enumerate(fields, start=1):
            row, col = ((index - 1) // 2) + 1, ((index - 1) % 2) * 2
            self.label(form, caption, 10, MUTED).grid(row=row, column=col, sticky="w", padx=(0, 10), pady=6)
            initial = "" if product is None else str(product[key])
            variable = tk.StringVar(value=initial)
            variables[key] = variable
            if key == "category":
                widget = ttk.Combobox(form, textvariable=variable, values=CATEGORIES, width=25)
            else:
                widget = self.entry(form, variable)
            widget.grid(row=row, column=col + 1, sticky="ew", padx=(0, 22), pady=6, ipady=5)
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        def submit():
            try:
                data = {
                    "name": variables["name"].get(),
                    "category": variables["category"].get(),
                    "price": float(variables["price"].get()),
                    "quantity": int(variables["quantity"].get()),
                    "supplier": variables["supplier"].get(),
                    "min_stock": int(variables["min_stock"].get()),
                }
                save(data)
            except (ValueError, OSError) as error:
                messagebox.showerror("Invalid product", str(error) or "Check the entered values.")

        self.button(form, "Save product", submit).grid(row=4, column=0, columnspan=4, sticky="w", pady=(14, 0))

    def show_stock(self):
        self.clear_content("Stock management", "Adjust stock by entering a positive number to add or negative number to remove.")
        products = self.inventory.all_products("name")
        holder = tk.Frame(self.content, bg=NAVY)
        holder.pack(fill="both", expand=True)
        tree = self.make_table(holder, PRODUCT_COLUMNS, products, height=14, select=True)
        controls = tk.Frame(self.content, bg=NAVY)
        controls.pack(fill="x", pady=15)
        change = tk.StringVar()
        self.entry(controls, change).pack(side="left", ipady=7, padx=(0, 8))

        def adjust():
            selected = tree.selection()
            try:
                if not selected:
                    raise ValueError("Select a product first.")
                amount = int(change.get())
                if not self.inventory.adjust_stock(int(selected[0]), amount):
                    raise ValueError("Product not found or stock cannot go below zero.")
                self.show_stock()
            except (ValueError, OSError) as error:
                messagebox.showerror("Stock not changed", str(error))
        self.button(controls, "Apply stock change", adjust).pack(side="left")

    def show_billing(self):
        self.clear_content("Sales / Billing", "Add products to a cart, then confirm the sale to save it and deduct stock.")
        self.cart = ShoppingCart()
        area = tk.Frame(self.content, bg=NAVY)
        area.pack(fill="both", expand=True)
        left = tk.Frame(area, bg=NAVY)
        right = tk.Frame(area, bg=NAVY)
        left.pack(side="left", fill="both", expand=True, padx=(0, 14))
        right.pack(side="left", fill="both", expand=True)
        self.label(left, "Products", 14, TEXT, True).pack(anchor="w", pady=(0, 8))
        product_tree = self.make_table(left, PRODUCT_COLUMNS, self.inventory.all_products(), height=12, select=True)
        controls = tk.Frame(left, bg=NAVY)
        controls.pack(fill="x", pady=10)
        quantity = tk.StringVar(value="1")
        self.entry(controls, quantity).pack(side="left", ipady=6, padx=(0, 8))
        self.label(right, "Shopping cart", 14, TEXT, True).pack(anchor="w", pady=(0, 8))
        cart_columns = (("id", "ID", 50), ("name", "Product", 130),
                        ("quantity", "Qty", 50), ("unit_price", "Each", 70),
                        ("subtotal", "Subtotal", 80))
        cart_tree = ttk.Treeview(right, columns=[c[0] for c in cart_columns],
                                 show="headings", height=12)
        for key, heading, width in cart_columns:
            cart_tree.heading(key, text=heading)
            cart_tree.column(key, width=width, anchor="w")
        cart_tree.pack(fill="both", expand=True)
        total_label = self.label(right, "Total: $0.00", 16, ACCENT, True)
        total_label.pack(anchor="e", pady=12)

        def refresh_cart():
            cart_tree.delete(*cart_tree.get_children())
            for product_id, name, count, price, subtotal in self.cart.display_rows():
                cart_tree.insert("", "end", iid=str(product_id),
                                 values=(product_id, name, count, f"${price:.2f}", f"${subtotal:.2f}"))
            total_label.configure(text=f"Total: ${self.cart.total():.2f}")

        def add_to_cart():
            selected = product_tree.selection()
            try:
                if not selected:
                    raise ValueError("Select a product first.")
                count = int(quantity.get())
                self.cart.add(self.inventory.product_map()[int(selected[0])], count)
                refresh_cart()
            except (ValueError, KeyError) as error:
                messagebox.showerror("Cannot add product", str(error))

        def remove_cart_item():
            selected = cart_tree.selection()
            if selected:
                self.cart.remove(int(selected[0]))
                refresh_cart()

        def finish_sale():
            if not self.cart.items:
                messagebox.showwarning("Empty cart", "Add at least one product.")
                return
            amount = self.cart.total()
            if not messagebox.askyesno("Confirm sale", f"Complete sale for ${amount:.2f}?"):
                return
            try:
                sale_id, total = checkout(self.db, self.user["user_id"], self.cart)
            except (ValueError, OSError) as error:
                messagebox.showerror("Sale not completed", str(error))
                return
            refresh_cart()
            product_tree.delete(*product_tree.get_children())
            for product in self.inventory.all_products():
                product_tree.insert("", "end", iid=str(product["id"]),
                                    values=tuple(product[key] for key, _, _ in PRODUCT_COLUMNS))
            messagebox.showinfo("Sale complete", f"Sale #{sale_id} saved. Total: ${total:.2f}")

        self.button(controls, "Add to cart", add_to_cart).pack(side="left")
        cart_actions = tk.Frame(right, bg=NAVY)
        cart_actions.pack(fill="x")
        self.button(cart_actions, "Remove line", remove_cart_item, True).pack(side="left")
        self.button(cart_actions, "Confirm sale", finish_sale).pack(side="right")


def run():
    app = InventoryApp()
    app.mainloop()
