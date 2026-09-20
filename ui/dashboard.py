import tkinter as tk
from tkinter import ttk, messagebox

from services.order_service import create_order
from database.order_repo import get_orders, get_order_items
from utils.pdf_generator import save_pdf_invoice


PRODUCTS = {
    "Pen": 10,
    "Notebook": 40,
    "Pencil": 5,
    "Marker": 25,
    "A4 Sheets Pack": 200,
    "File Folder": 30,
    "Stapler": 70,
}

# Professional procurement palette
COLOR_BG = "#F4F7FB"
COLOR_SIDEBAR = "#0F172A"
COLOR_SIDEBAR_HOVER = "#1E293B"
COLOR_NAV_ACTIVE = "#2563EB"
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_HOVER = "#1D4ED8"
COLOR_SUCCESS = "#059669"
COLOR_SUCCESS_HOVER = "#047857"
COLOR_MUTED_BTN = "#64748B"
COLOR_MUTED_HOVER = "#475569"
COLOR_CARD = "#FFFFFF"
COLOR_BORDER = "#E2E8F0"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#64748B"
COLOR_ROW_ALT = "#F8FAFC"
FONT = "Segoe UI"


def money(value):
    return f"Rs. {float(value):,.2f}"


class HoverButton(tk.Button):
    def __init__(self, master, hover_bg, **kwargs):
        self._normal_bg = kwargs.get("bg")
        self._hover_bg = hover_bg
        kwargs.setdefault("cursor", "hand2")
        kwargs.setdefault("relief", "flat")
        kwargs.setdefault("bd", 0)
        kwargs.setdefault("activebackground", hover_bg)
        super().__init__(master, **kwargs)
        self.bind("<Enter>", lambda _e: self.configure(bg=self._hover_bg))
        self.bind("<Leave>", lambda _e: self.configure(bg=self._normal_bg))

    def set_colors(self, bg, hover_bg):
        self._normal_bg = bg
        self._hover_bg = hover_bg
        self.configure(bg=bg, activebackground=hover_bg)


class DashboardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Purchase Order Generator")
        self.root.geometry("1180x720")
        self.root.minsize(980, 640)
        self.root.configure(bg=COLOR_BG)

        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        self._order_items = []
        self._last_order = None
        self._nav_buttons = {}
        self._active_screen = "home"
        self._line_total_var = tk.StringVar(value=money(0))
        self._item_count_var = tk.StringVar(value="0 items")
        self._status_var = tk.StringVar(value="Ready")
        self._search_var = tk.StringVar()

        self._configure_styles()
        self.build_layout()

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "App.Treeview",
            background=COLOR_CARD,
            fieldbackground=COLOR_CARD,
            foreground=COLOR_TEXT,
            rowheight=32,
            font=(FONT, 10),
            borderwidth=0,
        )
        style.configure(
            "App.Treeview.Heading",
            background="#EEF2FF",
            foreground="#1E3A8A",
            font=(FONT, 10, "bold"),
            relief="flat",
            padding=8,
        )
        style.map(
            "App.Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", COLOR_TEXT)],
        )
        style.configure(
            "App.TCombobox",
            fieldbackground=COLOR_CARD,
            background=COLOR_CARD,
            padding=6,
            font=(FONT, 10),
        )
        style.configure("Card.TFrame", background=COLOR_CARD)
        style.configure(
            "App.Horizontal.TScrollbar",
            background=COLOR_BORDER,
            troughcolor=COLOR_BG,
        )

    def build_layout(self):
        sidebar = tk.Frame(self.root, bg=COLOR_SIDEBAR, width=232)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=COLOR_SIDEBAR)
        brand.pack(fill="x", padx=20, pady=(28, 8))
        tk.Label(
            brand,
            text="PO",
            bg="#2563EB",
            fg="white",
            font=(FONT, 12, "bold"),
            width=3,
            pady=6,
        ).pack(side="left")
        titles = tk.Frame(brand, bg=COLOR_SIDEBAR)
        titles.pack(side="left", padx=10)
        tk.Label(
            titles,
            text="Order Desk",
            bg=COLOR_SIDEBAR,
            fg="white",
            font=(FONT, 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            titles,
            text="Purchase orders",
            bg=COLOR_SIDEBAR,
            fg="#94A3B8",
            font=(FONT, 9),
        ).pack(anchor="w")

        nav = tk.Frame(sidebar, bg=COLOR_SIDEBAR)
        nav.pack(fill="x", padx=14, pady=24)

        self._nav_buttons["home"] = self._nav_button(nav, "Home", self.show_welcome)
        self._nav_buttons["create"] = self._nav_button(nav, "Create order", self.create_order_screen)
        self._nav_buttons["orders"] = self._nav_button(nav, "Order history", self.view_orders_screen)

        tk.Label(
            sidebar,
            text="Stationery catalog",
            bg=COLOR_SIDEBAR,
            fg="#64748B",
            font=(FONT, 8),
        ).pack(side="bottom", pady=18)

        shell = tk.Frame(self.root, bg=COLOR_BG)
        shell.pack(side="left", fill="both", expand=True)

        self.header = tk.Frame(shell, bg=COLOR_CARD, highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.header.pack(fill="x")
        self.header_title = tk.Label(
            self.header, text="Dashboard", font=(FONT, 18, "bold"),
            bg=COLOR_CARD, fg=COLOR_TEXT,
        )
        self.header_title.pack(anchor="w", padx=28, pady=(16, 0))
        self.header_subtitle = tk.Label(
            self.header, text="Create and review purchase orders",
            font=(FONT, 10), bg=COLOR_CARD, fg=COLOR_MUTED,
        )
        self.header_subtitle.pack(anchor="w", padx=28, pady=(2, 16))

        self.main = tk.Frame(shell, bg=COLOR_BG)
        self.main.pack(side="top", fill="both", expand=True)

        status = tk.Frame(shell, bg=COLOR_CARD, highlightbackground=COLOR_BORDER, highlightthickness=1)
        status.pack(fill="x", side="bottom")
        tk.Label(
            status, textvariable=self._status_var, bg=COLOR_CARD, fg=COLOR_MUTED, font=(FONT, 9)
        ).pack(side="left", padx=16, pady=8)

        self.show_welcome()

    def _nav_button(self, parent, text, command):
        btn = HoverButton(
            parent,
            hover_bg=COLOR_SIDEBAR_HOVER,
            text=text,
            command=command,
            bg=COLOR_SIDEBAR,
            fg="#E2E8F0",
            font=(FONT, 11),
            anchor="w",
            padx=16,
            pady=10,
        )
        btn.pack(fill="x", pady=4)
        return btn

    def _set_nav(self, key):
        self._active_screen = key
        for name, btn in self._nav_buttons.items():
            if name == key:
                btn.set_colors(COLOR_NAV_ACTIVE, COLOR_PRIMARY_HOVER)
                btn.configure(fg="white")
            else:
                btn.set_colors(COLOR_SIDEBAR, COLOR_SIDEBAR_HOVER)
                btn.configure(fg="#E2E8F0")

    def _set_header(self, title, subtitle):
        self.header_title.configure(text=title)
        self.header_subtitle.configure(text=subtitle)

    def clear_main(self):
        for w in self.main.winfo_children():
            w.destroy()

    def _card(self, parent, **pack):
        wrap = tk.Frame(parent, bg=COLOR_BORDER)
        inner = tk.Frame(wrap, bg=COLOR_CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        wrap.pack(**pack)
        return inner

    def _primary_button(self, parent, text, command, bg=COLOR_PRIMARY, hover=COLOR_PRIMARY_HOVER):
        return HoverButton(
            parent,
            hover_bg=hover,
            text=text,
            command=command,
            bg=bg,
            fg="white",
            font=(FONT, 10, "bold"),
            padx=16,
            pady=8,
        )

    def show_welcome(self):
        self.clear_main()
        self._set_nav("home")
        self._set_header("Dashboard", "Overview of catalog and recent purchase orders")
        self._status_var.set("Ready")

        orders = []
        db_ok = True
        try:
            orders = get_orders()
        except Exception:
            db_ok = False

        body = tk.Frame(self.main, bg=COLOR_BG)
        body.pack(fill="both", expand=True, padx=28, pady=22)

        tk.Label(
            body,
            text="Welcome back",
            font=(FONT, 22, "bold"),
            bg=COLOR_BG,
            fg=COLOR_TEXT,
        ).pack(anchor="w")
        tk.Label(
            body,
            text="Build a purchase order from the stationery catalog, then export a PDF invoice.",
            font=(FONT, 11),
            bg=COLOR_BG,
            fg=COLOR_MUTED,
        ).pack(anchor="w", pady=(4, 18))

        stats = tk.Frame(body, bg=COLOR_BG)
        stats.pack(fill="x")

        latest_total = money(orders[0][1]) if orders else "—"
        latest_id = f"#{orders[0][0]}" if orders else "No orders yet"
        self._stat_card(stats, "Orders on file", str(len(orders)) if db_ok else "—", "Saved in the database")
        self._stat_card(stats, "Latest order", latest_total, latest_id)
        self._stat_card(stats, "Catalog items", str(len(PRODUCTS)), "Fixed product list")

        actions = tk.Frame(body, bg=COLOR_BG)
        actions.pack(fill="x", pady=22)
        self._primary_button(actions, "Create a new order", self.create_order_screen).pack(side="left")
        self._primary_button(
            actions, "View order history", self.view_orders_screen,
            bg=COLOR_MUTED_BTN, hover=COLOR_MUTED_HOVER,
        ).pack(side="left", padx=10)

        hint = self._card(body, fill="x", pady=(8, 0))
        tk.Label(
            hint,
            text="Tip: After generating an order, use Export PDF on the create screen or from order history.",
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=(FONT, 10),
            wraplength=780,
            justify="left",
        ).pack(anchor="w", padx=16, pady=14)

        if not db_ok:
            self._status_var.set("Could not load order stats. Check the database connection.")

    def _stat_card(self, parent, label, value, footnote):
        card = tk.Frame(parent, bg=COLOR_BORDER)
        inner = tk.Frame(card, bg=COLOR_CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(inner, text=label, bg=COLOR_CARD, fg=COLOR_MUTED, font=(FONT, 9)).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(inner, text=value, bg=COLOR_CARD, fg=COLOR_TEXT, font=(FONT, 22, "bold")).pack(anchor="w", padx=18)
        tk.Label(inner, text=footnote, bg=COLOR_CARD, fg="#94A3B8", font=(FONT, 9)).pack(anchor="w", padx=18, pady=(0, 14))
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))

    def create_order_screen(self):
        self.clear_main()
        self._set_nav("create")
        self._set_header("Create purchase order", "Add catalog items, generate an order, then export a PDF")
        self._order_items = []
        self._line_total_var.set(money(0))
        self._item_count_var.set("0 items")
        self._status_var.set("Add products to the draft order")

        body = tk.Frame(self.main, bg=COLOR_BG)
        body.pack(fill="both", expand=True, padx=28, pady=18)

        picker = self._card(body, fill="x")
        row = tk.Frame(picker, bg=COLOR_CARD)
        row.pack(fill="x", padx=16, pady=14)

        tk.Label(row, text="Product", bg=COLOR_CARD, fg=COLOR_MUTED, font=(FONT, 9)).grid(row=0, column=0, sticky="w")
        self._product_var = tk.StringVar()
        self._product_box = ttk.Combobox(
            row,
            textvariable=self._product_var,
            values=list(PRODUCTS.keys()),
            state="readonly",
            width=28,
            style="App.TCombobox",
            font=(FONT, 10),
        )
        self._product_box.grid(row=1, column=0, padx=(0, 12), pady=(2, 0))

        tk.Label(row, text="Quantity", bg=COLOR_CARD, fg=COLOR_MUTED, font=(FONT, 9)).grid(row=0, column=1, sticky="w")
        self._qty_var = tk.StringVar(value="1")
        qty_entry = tk.Entry(
            row, textvariable=self._qty_var, width=8, font=(FONT, 10),
            relief="solid", bd=1, highlightthickness=0,
        )
        qty_entry.grid(row=1, column=1, padx=(0, 12), pady=(2, 0), ipady=6)

        self._unit_price_var = tk.StringVar(value="Unit price: —")
        tk.Label(
            row, textvariable=self._unit_price_var, bg=COLOR_CARD, fg=COLOR_TEXT, font=(FONT, 10)
        ).grid(row=1, column=2, padx=(0, 16))

        self._product_box.bind("<<ComboboxSelected>>", self._on_product_selected)

        self._primary_button(row, "Add item", self._add_item).grid(row=1, column=3, padx=(0, 8))
        self._primary_button(
            row, "Remove selected", self._remove_selected,
            bg=COLOR_MUTED_BTN, hover=COLOR_MUTED_HOVER,
        ).grid(row=1, column=4)

        table_card = self._card(body, fill="both", expand=True, pady=(14, 0))
        table_wrap = tk.Frame(table_card, bg=COLOR_CARD)
        table_wrap.pack(fill="both", expand=True, padx=12, pady=12)

        columns = ("product", "price", "qty", "total")
        self._order_table = ttk.Treeview(
            table_wrap, columns=columns, show="headings", style="App.Treeview", selectmode="browse"
        )
        headings = {
            "product": ("Product", 320, "w", True),
            "price": ("Unit price", 140, "center", False),
            "qty": ("Qty", 80, "center", False),
            "total": ("Line total", 150, "center", False),
        }
        for key, (label, width, anchor, stretch) in headings.items():
            self._order_table.heading(key, text=label, anchor=anchor)
            self._order_table.column(key, width=width, minwidth=width, anchor=anchor, stretch=stretch)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self._order_table.yview)
        self._order_table.configure(yscrollcommand=scroll.set)
        self._order_table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self._order_table.tag_configure("odd", background=COLOR_CARD)
        self._order_table.tag_configure("even", background=COLOR_ROW_ALT)

        footer = tk.Frame(body, bg=COLOR_BG)
        footer.pack(fill="x", pady=(14, 0))

        totals = tk.Frame(footer, bg=COLOR_BG)
        totals.pack(side="left")
        tk.Label(totals, textvariable=self._item_count_var, bg=COLOR_BG, fg=COLOR_MUTED, font=(FONT, 10)).pack(anchor="w")
        tk.Label(totals, text="Grand total", bg=COLOR_BG, fg=COLOR_MUTED, font=(FONT, 9)).pack(anchor="w")
        tk.Label(
            totals, textvariable=self._line_total_var, bg=COLOR_BG, fg=COLOR_TEXT, font=(FONT, 20, "bold")
        ).pack(anchor="w")

        actions = tk.Frame(footer, bg=COLOR_BG)
        actions.pack(side="right")
        self._generate_btn = self._primary_button(
            actions, "Generate order", self._generate_order, bg=COLOR_SUCCESS, hover=COLOR_SUCCESS_HOVER
        )
        self._generate_btn.pack(side="left")
        self._export_btn = self._primary_button(
            actions, "Export PDF", self._export_pdf, bg=COLOR_MUTED_BTN, hover=COLOR_MUTED_HOVER
        )
        self._export_btn.pack(side="left", padx=(10, 0))
        self._export_btn.configure(state="disabled")

        qty_entry.bind("<Return>", lambda _e: self._add_item())

    def _on_product_selected(self, _event=None):
        product = self._product_var.get()
        if product:
            self._unit_price_var.set(f"Unit price: {money(PRODUCTS[product])}")

    def _refresh_order_table(self):
        self._order_table.delete(*self._order_table.get_children())
        grand = 0
        for i, (product, price, qty, total) in enumerate(self._order_items):
            tag = "even" if i % 2 else "odd"
            self._order_table.insert(
                "", "end",
                values=(product, money(price), qty, money(total)),
                tags=(tag,),
            )
            grand += total
        count = len(self._order_items)
        self._item_count_var.set(f"{count} item" if count == 1 else f"{count} items")
        self._line_total_var.set(money(grand))

    def _add_item(self):
        product = self._product_var.get()
        qty = self._qty_var.get().strip()

        if not product:
            messagebox.showerror("Missing product", "Select a product from the catalog.")
            return
        if not qty.isdigit() or int(qty) <= 0:
            messagebox.showerror("Invalid quantity", "Enter a whole number greater than zero.")
            return

        qty = int(qty)
        price = PRODUCTS[product]
        total = price * qty
        self._order_items.append((product, price, qty, total))
        self._refresh_order_table()
        self._product_box.set("")
        self._qty_var.set("1")
        self._unit_price_var.set("Unit price: —")
        self._status_var.set(f"Added {qty} × {product}")

    def _remove_selected(self):
        selected = self._order_table.selection()
        if not selected:
            messagebox.showinfo("Nothing selected", "Select a line item to remove.")
            return
        index = self._order_table.index(selected[0])
        del self._order_items[index]
        self._refresh_order_table()
        self._status_var.set("Line item removed")

    def _generate_order(self):
        if not self._order_items:
            messagebox.showerror("Empty order", "Add at least one item before generating.")
            return
        try:
            order_id, total, dt = create_order(self._order_items)
        except Exception as exc:
            messagebox.showerror("Could not save order", str(exc))
            return

        self._last_order = (order_id, list(self._order_items), total, dt)
        self._export_btn.configure(state="normal")
        self._status_var.set(f"Order #{order_id} saved · {money(total)}")
        messagebox.showinfo(
            "Order created",
            f"Order #{order_id} was saved.\nTotal: {money(total)}\nYou can export a PDF now.",
        )

    def _export_pdf(self):
        if not self._last_order:
            messagebox.showinfo("No order yet", "Generate an order first, then export.")
            return
        path = save_pdf_invoice(*self._last_order)
        messagebox.showinfo("PDF Saved", f"Saved as:\n{path}")

    def view_orders_screen(self):
        self.clear_main()
        self._set_nav("orders")
        self._set_header("Order history", "Search saved orders, inspect line items, or export a PDF")
        self._search_var.set("")

        body = tk.Frame(self.main, bg=COLOR_BG)
        body.pack(fill="both", expand=True, padx=28, pady=18)

        toolbar = self._card(body, fill="x")
        bar = tk.Frame(toolbar, bg=COLOR_CARD)
        bar.pack(fill="x", padx=16, pady=12)
        tk.Label(bar, text="Search by ID, total, or date", bg=COLOR_CARD, fg=COLOR_MUTED, font=(FONT, 9)).pack(side="left")
        search = tk.Entry(
            bar, textvariable=self._search_var, font=(FONT, 10),
            relief="solid", bd=1, width=36,
        )
        search.pack(side="left", padx=10, ipady=6)
        self._search_var.trace_add("write", lambda *_: self._fill_orders_table())

        self._primary_button(bar, "View items", self._view_selected_items).pack(side="right")
        self._primary_button(
            bar, "Export PDF", self._export_selected_order,
            bg=COLOR_MUTED_BTN, hover=COLOR_MUTED_HOVER,
        ).pack(side="right", padx=8)

        table_card = self._card(body, fill="both", expand=True, pady=(14, 0))
        table_wrap = tk.Frame(table_card, bg=COLOR_CARD)
        table_wrap.pack(fill="both", expand=True, padx=12, pady=12)

        columns = ("id", "total", "date")
        self._orders_table = ttk.Treeview(
            table_wrap, columns=columns, show="headings", style="App.Treeview", selectmode="browse"
        )
        for key, label, width, anchor, stretch in (
            ("id", "Order ID", 110, "center", False),
            ("total", "Total", 150, "center", False),
            ("date", "Date & time", 420, "w", True),
        ):
            self._orders_table.heading(key, text=label, anchor=anchor)
            self._orders_table.column(key, width=width, minwidth=width, anchor=anchor, stretch=stretch)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self._orders_table.yview)
        self._orders_table.configure(yscrollcommand=scroll.set)
        self._orders_table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self._orders_table.tag_configure("odd", background=COLOR_CARD)
        self._orders_table.tag_configure("even", background=COLOR_ROW_ALT)
        self._orders_table.bind("<Double-1>", lambda _e: self._view_selected_items())

        self._orders_cache = []
        try:
            self._orders_cache = list(get_orders())
            self._status_var.set(f"{len(self._orders_cache)} orders loaded")
        except Exception as exc:
            self._status_var.set("Could not load orders")
            messagebox.showerror("Database error", str(exc))

        self._fill_orders_table()

        tk.Label(
            body,
            text="Double-click a row to open line items.",
            bg=COLOR_BG,
            fg=COLOR_MUTED,
            font=(FONT, 9),
        ).pack(anchor="w", pady=(10, 0))

    def _fill_orders_table(self):
        if not hasattr(self, "_orders_table"):
            return
        query = self._search_var.get().strip().lower()
        self._orders_table.delete(*self._orders_table.get_children())
        shown = 0
        for row in self._orders_cache:
            oid, total, dt = row
            haystack = f"{oid} {total} {dt}".lower()
            if query and query not in haystack:
                continue
            tag = "even" if shown % 2 else "odd"
            self._orders_table.insert(
                "", "end",
                values=(oid, money(total), dt),
                tags=(tag,),
            )
            shown += 1
        if shown == 0:
            self._status_var.set("No matching orders")
        else:
            self._status_var.set(f"Showing {shown} of {len(self._orders_cache)} orders")

    def _selected_order_id(self):
        selected = self._orders_table.selection()
        if not selected:
            messagebox.showinfo("Select an order", "Choose a row first.")
            return None
        return self._orders_table.item(selected[0], "values")[0]

    def _view_selected_items(self):
        oid = self._selected_order_id()
        if oid is None:
            return
        try:
            items = get_order_items(oid)
        except Exception as exc:
            messagebox.showerror("Could not load items", str(exc))
            return

        win = tk.Toplevel(self.root)
        win.title(f"Order #{oid}")
        win.geometry("620x380")
        win.configure(bg=COLOR_BG)
        win.transient(self.root)

        tk.Label(
            win, text=f"Line items · Order #{oid}",
            font=(FONT, 14, "bold"), bg=COLOR_BG, fg=COLOR_TEXT,
        ).pack(anchor="w", padx=16, pady=(16, 8))

        wrap = tk.Frame(win, bg=COLOR_CARD)
        wrap.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        tv = ttk.Treeview(
            wrap,
            columns=("product", "price", "qty", "total"),
            show="headings",
            style="App.Treeview",
        )
        for key, label, width, anchor in (
            ("product", "Product", 200, "w"),
            ("price", "Price", 100, "e"),
            ("qty", "Qty", 70, "center"),
            ("total", "Total", 110, "e"),
        ):
            tv.heading(key, text=label)
            tv.column(key, width=width, anchor=anchor)
        tv.pack(fill="both", expand=True, padx=8, pady=8)

        grand = 0
        for i, item in enumerate(items):
            product, price, qty, total = item
            grand += float(total)
            tv.insert(
                "", "end",
                values=(product, money(price), qty, money(total)),
                tags=("even" if i % 2 else "odd",),
            )
        tv.tag_configure("odd", background=COLOR_CARD)
        tv.tag_configure("even", background=COLOR_ROW_ALT)

        tk.Label(
            win, text=f"Grand total  {money(grand)}",
            font=(FONT, 11, "bold"), bg=COLOR_BG, fg=COLOR_TEXT,
        ).pack(anchor="e", padx=16, pady=(0, 12))

    def _export_selected_order(self):
        oid = self._selected_order_id()
        if oid is None:
            return
        selected = self._orders_table.item(self._orders_table.selection()[0], "values")
        total_label, dt = selected[1], selected[2]
        try:
            items = get_order_items(oid)
        except Exception as exc:
            messagebox.showerror("Could not load items", str(exc))
            return
        if not items:
            messagebox.showinfo("Empty order", "This order has no line items to export.")
            return
        numeric_total = sum(float(i[3]) for i in items)
        path = save_pdf_invoice(oid, items, numeric_total, dt)
        self._status_var.set(f"PDF exported for order #{oid} ({total_label})")
        messagebox.showinfo("PDF Saved", f"Saved as:\n{path}")
