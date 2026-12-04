import csv
from datetime import date
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import db

# --- Contemporary Fashion Retail Palette ---
NAV_DARK = "#111827"           # Deep midnight slate top bar
NAV_HOVER = "#1F2937"          # Subtle slate hover
TEAL_PRIMARY = "#0F766E"       # Deep editorial emerald-teal
TEAL_HOVER = "#115E59"         # Darker teal hover
TEAL_SOFT = "#CCFBF1"          # Soft mint-teal highlight
TEAL_TEXT = "#0F766E"

PAGE_BG = "#F3F4F6"            # Cool studio grey canvas
WHITE = "#FFFFFF"              # Pure card surface
ZEBRA_ROW = "#F9FAFB"          # Subtle alternating table row
TABLE_HEAD_BG = "#F1F5F9"      # Crisp slate table header
INPUT_BG = "#F9FAFB"           # Soft off-white input fill
INK = "#111827"                # High-contrast charcoal text
MUTED = "#6B7280"              # Neutral cool grey secondary text
LINE = "#E5E7EB"               # Clean 1px hairline border
PILL_BG = "#E5E7EB"            # Neutral badge/button fill

ALERT_BG = "#FEF2F2"           # Soft rose alert background
ALERT_BORDER = "#FECACA"       # Soft rose border
ALERT_RED = "#B91C1C"          # Deep crimson for out-of-stock / delete
SUCCESS_GREEN = "#15803D"      # Forest green for completed / in-stock
WARN_BG = "#FFFBEB"            # Warm amber tint for low stock / reserved
WARN_AMBER = "#B45309"         # Rich ochre-amber text

CATEGORY_PREFIX = {
    "Tops": "TOP",
    "Bottoms": "BTM",
    "Outerwear": "OUT",
    "Dresses": "DRS",
    "Footwear": "FTW",
    "Accessories": "ACC",
}

CATEGORIES = list(CATEGORY_PREFIX.keys())
SIZES = ["XS", "S", "M", "L", "XL", "XXL", "28", "30", "32", "34", "Free Size"]


def _suggest_next_code(existing_codes, prefix, start_num=101, pad=3):
    max_num = start_num - 1
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$", re.IGNORECASE)
    for code in existing_codes:
        m = pattern.match((code or "").strip())
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"{prefix}-{max_num + 1:0{pad}d}"


def _format_contact_pair(phone, email):
    parts = [p.strip() for p in (phone, email) if (p or "").strip()]
    return " · ".join(parts) if parts else "—"


def apply_styles(root):
    try:
        root.title("ThreadLine — Apparel Inventory & POS")
    except tk.TclError:
        pass

    style = ttk.Style(root)
    style.theme_use("clam")

    root.option_add("*TCombobox*Listbox.background", WHITE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", TEAL_PRIMARY)
    root.option_add("*TCombobox*Listbox.selectForeground", WHITE)

    style.configure(
        "TButton",
        font=("Segoe UI", 9),
        padding=(12, 7),
        background=WHITE,
        foreground=INK,
        bordercolor=LINE,
        borderwidth=1,
        relief="solid",
    )
    style.map("TButton", background=[("active", ZEBRA_ROW)])

    style.configure(
        "Primary.TButton",
        font=("Segoe UI Semibold", 9),
        padding=(14, 7),
        background=TEAL_PRIMARY,
        foreground=WHITE,
        borderwidth=0,
    )
    style.map("Primary.TButton", background=[("active", TEAL_HOVER)])

    style.configure(
        "Danger.TButton",
        font=("Segoe UI Semibold", 9),
        padding=(12, 7),
        background=WHITE,
        foreground=ALERT_RED,
        bordercolor=ALERT_BORDER,
        borderwidth=1,
        relief="solid",
    )
    style.map("Danger.TButton", background=[("active", ALERT_BG)])

    style.configure(
        "TCombobox",
        font=("Segoe UI", 9),
        padding=5,
        fieldbackground=WHITE,
        background=TABLE_HEAD_BG,
        foreground=INK,
        bordercolor=LINE,
        arrowcolor=INK,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", WHITE)],
        selectbackground=[("readonly", WHITE)],
        selectforeground=[("readonly", INK)],
    )

    style.configure(
        "TEntry",
        fieldbackground=WHITE,
        foreground=INK,
        bordercolor=LINE,
        insertcolor=INK,
        padding=5,
    )

    style.configure(
        "Treeview",
        rowheight=34,
        font=("Segoe UI", 9),
        background=WHITE,
        fieldbackground=WHITE,
        foreground=INK,
        borderwidth=0,
    )
    style.map(
        "Treeview",
        background=[("selected", TEAL_PRIMARY)],
        foreground=[("selected", WHITE)],
    )
    style.configure(
        "Treeview.Heading",
        font=("Segoe UI Semibold", 9),
        background=TABLE_HEAD_BG,
        foreground=INK,
        relief="flat",
    )
    style.map("Treeview.Heading", background=[("active", LINE)])


def open_garment_modal(parent, app, edit_garment=None):
    win = tk.Toplevel(parent)
    win.title("Edit Garment" if edit_garment else "New Garment")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text="Edit Garment Details" if edit_garment else "Add New Garment",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 14),
    ).pack(anchor="w", pady=(0, 10))

    code_e = ttk.Entry(frame, width=38)
    name_e = ttk.Entry(frame, width=38)
    cat_cb = ttk.Combobox(frame, values=CATEGORIES, state="readonly", width=36)
    size_cb = ttk.Combobox(frame, values=SIZES, width=36)
    color_e = ttk.Entry(frame, width=38)
    price_e = ttk.Entry(frame, width=38)
    stock_e = ttk.Entry(frame, width=38)
    reorder_e = ttk.Entry(frame, width=38)

    existing_codes = [g["item_code"] for g in app.data.get("garments", [])]

    if edit_garment:
        code_e.insert(0, edit_garment["item_code"])
        code_e.config(state="disabled")
        name_e.insert(0, edit_garment["name"])
        cat_cb.set(edit_garment["category"])
        size_cb.set(edit_garment["size"])
        color_e.insert(0, edit_garment["color"])
        price_e.insert(0, f"{edit_garment['unit_price']:.2f}")
        stock_e.insert(0, str(edit_garment["stock_qty"]))
        reorder_e.insert(0, str(edit_garment["reorder_level"]))
    else:
        cat_cb.set("Tops")
        code_e.insert(0, _suggest_next_code(existing_codes, "TOP", 101, 3))
        size_cb.set("M")
        color_e.insert(0, "Black")
        price_e.insert(0, "35.00")
        stock_e.insert(0, "10")
        reorder_e.insert(0, "3")

        def on_cat_change(_=None):
            curr = code_e.get().strip().upper()
            known_prefixes = tuple(f"{p}-" for p in CATEGORY_PREFIX.values())
            if not curr or curr.startswith(known_prefixes):
                prefix = CATEGORY_PREFIX.get(cat_cb.get(), "ITM")
                start_map = {"TOP": 101, "BTM": 201, "OUT": 301, "DRS": 401, "FTW": 501, "ACC": 601}
                code_e.delete(0, "end")
                code_e.insert(0, _suggest_next_code(existing_codes, prefix, start_map.get(prefix, 101), 3))

        cat_cb.bind("<<ComboboxSelected>>", on_cat_change)

    for lbl, w in [
        ("SKU / Item Code", code_e),
        ("Garment Name", name_e),
        ("Category", cat_cb),
        ("Size", size_cb),
        ("Color / Wash", color_e),
        ("Unit Price ($)", price_e),
        ("Stock Quantity", stock_e),
        ("Low-Stock Alert Threshold", reorder_e),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(4, 1))
        w.pack(fill="x", pady=(0, 4))

    def save(_=None):
        try:
            uid = app.current_user["id"]
            if edit_garment:
                db.update_garment(
                    uid, edit_garment["id"], name_e.get(), cat_cb.get(),
                    size_cb.get(), color_e.get(), price_e.get(), stock_e.get(), reorder_e.get(),
                )
                msg = f"Updated '{name_e.get().strip()}'."
            else:
                db.add_garment(
                    uid, code_e.get(), name_e.get(), cat_cb.get(),
                    size_cb.get(), color_e.get(), price_e.get(), stock_e.get(), reorder_e.get(),
                )
                msg = f"Added '{name_e.get().strip()}' to catalog."
            win.destroy()
            app.refresh_data(flash_msg=msg, flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(12, 0))
    ttk.Button(btns, text="Save Garment", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    name_e.focus_set()


def open_customer_modal(parent, app, edit_customer=None):
    win = tk.Toplevel(parent)
    win.title("Edit Client" if edit_customer else "New Client")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text="Edit Client Profile" if edit_customer else "Add New Client",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 14),
    ).pack(anchor="w", pady=(0, 10))

    code_e = ttk.Entry(frame, width=40)
    name_e = ttk.Entry(frame, width=40)
    tier_cb = ttk.Combobox(
        frame, values=["Regular", "VIP Member", "Boutique Reseller", "Stylist Partner"], width=38
    )
    cnt_e = ttk.Entry(frame, width=40)
    email_e = ttk.Entry(frame, width=40)

    if edit_customer:
        code_e.insert(0, edit_customer["code_no"])
        name_e.insert(0, edit_customer["full_name"])
        tier_cb.set(edit_customer["customer_tier"])
        cnt_e.insert(0, edit_customer.get("contact") or "")
        email_e.insert(0, edit_customer.get("email") or "")
    else:
        existing_codes = [c["code_no"] for c in app.data.get("customers", [])]
        code_e.insert(0, _suggest_next_code(existing_codes, "CUST", 1, 2))
        tier_cb.set("Regular")

    for lbl, w in [
        ("Client Code", code_e),
        ("Full Name", name_e),
        ("Membership Tier", tier_cb),
        ("Contact Number", cnt_e),
        ("Email Address", email_e),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(4, 1))
        w.pack(fill="x", pady=(0, 5))

    def save(_=None):
        try:
            uid = app.current_user["id"]
            if edit_customer:
                db.update_customer(
                    uid, edit_customer["id"], code_e.get(), name_e.get(),
                    tier_cb.get(), cnt_e.get(), email_e.get(),
                )
                msg = f"Updated client '{name_e.get().strip()}'."
            else:
                db.add_customer(
                    uid, code_e.get(), name_e.get(),
                    tier_cb.get(), cnt_e.get(), email_e.get(),
                )
                msg = f"Added client '{name_e.get().strip()}'."
            win.destroy()
            app.refresh_data(flash_msg=msg, flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(12, 0))
    ttk.Button(btns, text="Save Client", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    name_e.focus_set()


def open_edit_notes_modal(parent, app, order):
    win = tk.Toplevel(parent)
    win.title(f"Order #{order['id']} Notes")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text=f"{order['garment_name']} ({order['size']})",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 14),
    ).pack(anchor="w", pady=(0, 4))
    tk.Label(
        frame,
        text=f"Client: {order['customer_name']} · Qty: {order['qty']} · Total: ${order['total_amount']:,.2f}",
        bg=WHITE, fg=MUTED, font=("Segoe UI", 9),
    ).pack(anchor="w", pady=(0, 10))

    notes_e = ttk.Entry(frame, width=44)
    notes_e.insert(0, order.get("notes") or "")
    tk.Label(frame, text="Order / Fitting Notes", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(2, 2))
    notes_e.pack(fill="x", pady=(0, 8))

    def save(_=None):
        try:
            db.update_order_notes(app.current_user["id"], order["id"], notes_e.get())
            win.destroy()
            app.refresh_data(flash_msg=f"Updated notes for order #{order['id']}.", flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(8, 0))
    ttk.Button(btns, text="Save Notes", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    notes_e.focus_set()


def open_customer_history_modal(parent, app, customer):
    win = tk.Toplevel(parent)
    win.title(f"Purchase History — {customer['full_name']}")
    win.configure(bg=PAGE_BG)
    win.geometry("900x490")
    win.minsize(740, 380)
    win.transient(parent)
    win.grab_set()

    wrap = tk.Frame(win, bg=PAGE_BG, padx=20, pady=16)
    wrap.pack(fill="both", expand=True)
    wrap.grid_columnconfigure(0, weight=1)
    wrap.grid_rowconfigure(2, weight=1)

    header = tk.Frame(wrap, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=16, pady=12)
    header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    tk.Label(
        header,
        text=f"{customer['full_name']} ({customer['code_no']}) — {customer['customer_tier']}",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 13),
    ).pack(anchor="w")
    tk.Label(
        header,
        text=f"Contact: {_format_contact_pair(customer.get('contact'), customer.get('email'))}",
        bg=WHITE, fg=MUTED, font=("Segoe UI", 9),
    ).pack(anchor="w", pady=(2, 0))

    c_orders = [o for o in app.data["orders"] if o["customer_id"] == customer["id"]]
    completed_spent = sum(o["total_amount"] for o in c_orders if o["status"] == "COMPLETED")
    reserved_cnt = sum(1 for o in c_orders if o["status"] == "RESERVED")
    returned_cnt = sum(1 for o in c_orders if o["status"] == "RETURNED")

    stats = tk.Frame(wrap, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
    stats.grid(row=1, column=0, sticky="ew", pady=(0, 10))
    for idx, (lbl, val, col) in enumerate([
        ("TOTAL ORDERS", str(len(c_orders)), INK),
        ("COMPLETED SPEND", f"${completed_spent:,.2f}", SUCCESS_GREEN),
        ("ACTIVE RESERVED", str(reserved_cnt), WARN_AMBER),
        ("RETURNED", str(returned_cnt), ALERT_RED),
    ]):
        stats.grid_columnconfigure(idx, weight=1, uniform="cstat")
        cell = tk.Frame(stats, bg=WHITE, padx=14, pady=8)
        cell.grid(row=0, column=idx, sticky="ew")
        tk.Label(cell, text=lbl, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w")
        tk.Label(cell, text=val, bg=WHITE, fg=col, font=("Segoe UI Bold", 14)).pack(anchor="w")

    table_box = tk.Frame(wrap, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
    table_box.grid(row=2, column=0, sticky="nsew")
    table_box.grid_columnconfigure(0, weight=1)
    table_box.grid_rowconfigure(0, weight=1)

    cols = ("id", "garment", "size_color", "qty", "total", "order_date", "status", "notes")
    tree = ttk.Treeview(table_box, columns=cols, show="headings", selectmode="browse")
    vsb = ttk.Scrollbar(table_box, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")

    specs = [
        ("id", "ID", 45, False, "w"),
        ("garment", "Garment", 210, True, "w"),
        ("size_color", "Size / Color", 120, False, "w"),
        ("qty", "Qty", 50, False, "center"),
        ("total", "Total", 90, False, "e"),
        ("order_date", "Date", 95, False, "w"),
        ("status", "Status", 95, False, "w"),
        ("notes", "Notes", 160, True, "w"),
    ]
    for cid, htext, w, stretch, anc in specs:
        tree.heading(cid, text=htext, anchor=anc)
        tree.column(cid, width=w, minwidth=40, stretch=stretch, anchor=anc)

    tree.tag_configure("odd", background=ZEBRA_ROW)
    tree.tag_configure("even", background=WHITE)
    tree.tag_configure("reserved", background=WARN_BG, foreground=WARN_AMBER)
    tree.tag_configure("returned", background=ALERT_BG, foreground=ALERT_RED)
    tree.tag_configure("completed", foreground=SUCCESS_GREEN)

    for idx, o in enumerate(c_orders):
        row_tags = ["odd" if idx % 2 else "even"]
        if o["status"] == "RESERVED":
            row_tags.append("reserved")
        elif o["status"] == "RETURNED":
            row_tags.append("returned")
        else:
            row_tags.append("completed")
        tree.insert(
            "", "end", tags=tuple(row_tags),
            values=[
                o["id"],
                f"{o['garment_name']} [{o['item_code']}]",
                f"{o['size']} · {o['color']}",
                o["qty"],
                f"${o['total_amount']:,.2f}",
                o["order_date"],
                o["status"],
                o["notes"] or "—",
            ],
        )

    footer = tk.Frame(wrap, bg=PAGE_BG)
    footer.grid(row=3, column=0, sticky="ew", pady=(10, 0))
    ttk.Button(footer, text="Close", style="Primary.TButton", command=win.destroy).pack(side="right")
    win.bind("<Escape>", lambda _e: win.destroy())


class AuthView(tk.Frame):
    """Centered, minimalist editorial authentication card with zero walking sprites."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=PAGE_BG)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_ui()

    def cleanup(self):
        pass

    def _build_ui(self):
        bg_canvas = tk.Canvas(self, bg=PAGE_BG, highlightthickness=0, bd=0)
        bg_canvas.grid(row=0, column=0, sticky="nsew")

        def draw_backdrop(_=None):
            if not bg_canvas.winfo_exists():
                return
            w = max(bg_canvas.winfo_width(), 600)
            h = max(bg_canvas.winfo_height(), 500)
            bg_canvas.delete("grid")
            bg_canvas.create_rectangle(0, 0, w, int(h * 0.34), fill=NAV_DARK, outline="", tags="grid")
            bg_canvas.create_rectangle(0, int(h * 0.34), w, int(h * 0.34) + 3, fill=TEAL_PRIMARY, outline="", tags="grid")

        bg_canvas.bind("<Configure>", draw_backdrop)

        card = tk.Frame(
            self, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=40, pady=34
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=430)
        card.grid_columnconfigure(0, weight=1)

        brand_hdr = tk.Frame(card, bg=WHITE)
        brand_hdr.grid(row=0, column=0, sticky="ew", pady=(0, 18))

        badge = tk.Label(
            brand_hdr, text="TL", bg=NAV_DARK, fg=WHITE,
            font=("Segoe UI Bold", 12), width=3, pady=4,
        )
        badge.pack(side="left")

        title_stack = tk.Frame(brand_hdr, bg=WHITE)
        title_stack.pack(side="left", padx=(12, 0))
        tk.Label(
            title_stack, text="THREADLINE", bg=WHITE, fg=INK, font=("Segoe UI Bold", 15)
        ).pack(anchor="w")
        tk.Label(
            title_stack, text="Apparel Inventory & Point of Sale", bg=WHITE, fg=MUTED, font=("Segoe UI", 8)
        ).pack(anchor="w")

        is_signup = tk.BooleanVar(value=False)
        show_pw_var = tk.BooleanVar(value=False)

        tab_bar = tk.Frame(card, bg=TABLE_HEAD_BG, padx=3, pady=3)
        tab_bar.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        tab_bar.grid_columnconfigure(0, weight=1, uniform="authmode")
        tab_bar.grid_columnconfigure(1, weight=1, uniform="authmode")

        signin_tab = tk.Button(
            tab_bar, text="Sign In", relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI Semibold", 9), pady=6,
        )
        signin_tab.grid(row=0, column=0, sticky="ew")

        signup_tab = tk.Button(
            tab_bar, text="Create Account", relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI Semibold", 9), pady=6,
        )
        signup_tab.grid(row=0, column=1, sticky="ew")

        tk.Label(
            card, text="USERNAME", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8), anchor="w"
        ).grid(row=2, column=0, sticky="ew", pady=(0, 4))

        user_entry = tk.Entry(
            card, font=("Segoe UI", 10), bg=INPUT_BG, fg=INK,
            insertbackground=INK, relief="solid", bd=1,
            highlightthickness=1, highlightbackground=LINE, highlightcolor=TEAL_PRIMARY,
        )
        user_entry.grid(row=3, column=0, sticky="ew", ipady=7, pady=(0, 14))

        pw_label_row = tk.Frame(card, bg=WHITE)
        pw_label_row.grid(row=4, column=0, sticky="ew", pady=(0, 4))
        tk.Label(
            pw_label_row, text="PASSWORD", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)
        ).pack(side="left")

        def toggle_pw():
            pw_entry.config(show="" if show_pw_var.get() else "•")

        tk.Checkbutton(
            pw_label_row,
            text="Show password",
            variable=show_pw_var,
            command=toggle_pw,
            bg=WHITE,
            fg=MUTED,
            activebackground=WHITE,
            activeforeground=INK,
            font=("Segoe UI", 8),
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        ).pack(side="right")

        pw_entry = tk.Entry(
            card, font=("Segoe UI", 10), bg=INPUT_BG, fg=INK,
            insertbackground=INK, relief="solid", bd=1, show="•",
            highlightthickness=1, highlightbackground=LINE, highlightcolor=TEAL_PRIMARY,
        )
        pw_entry.grid(row=5, column=0, sticky="ew", ipady=7, pady=(0, 10))

        error_lbl = tk.Label(
            card, text="", bg=WHITE, fg=ALERT_RED,
            font=("Segoe UI Semibold", 9), wraplength=340, justify="left",
        )
        error_lbl.grid(row=6, column=0, sticky="w", pady=(0, 8))

        def submit_auth(_=None):
            if not self.app.db_ready:
                self.app.prepare_database()
            if not self.app.db_ready:
                error_lbl.config(text=f"MySQL unavailable: {self.app.db_error}")
                return
            try:
                user = (
                    db.register_user(user_entry.get(), pw_entry.get())
                    if is_signup.get()
                    else db.authenticate_user(user_entry.get(), pw_entry.get())
                )
                self.app.on_authenticated(user)
            except db.TrackerError as err:
                error_lbl.config(text=str(err))

        submit_btn = tk.Button(
            card,
            text="Sign In to Workspace",
            bg=TEAL_PRIMARY,
            fg=WHITE,
            activebackground=TEAL_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Bold", 10),
            pady=10,
            command=submit_auth,
        )
        submit_btn.grid(row=7, column=0, sticky="ew", pady=(4, 14))

        def set_mode(signup_mode):
            is_signup.set(signup_mode)
            error_lbl.config(text="")
            user_entry.delete(0, "end")
            pw_entry.delete(0, "end")
            if signup_mode:
                signin_tab.config(bg=TABLE_HEAD_BG, fg=MUTED)
                signup_tab.config(bg=WHITE, fg=INK)
                submit_btn.config(text="Create Staff Account")
            else:
                signin_tab.config(bg=WHITE, fg=INK)
                signup_tab.config(bg=TABLE_HEAD_BG, fg=MUTED)
                submit_btn.config(text="Sign In to Workspace")
                user_entry.insert(0, "stylist")
                pw_entry.insert(0, "Thread123!")
            user_entry.focus_set()

        signin_tab.config(command=lambda: set_mode(False))
        signup_tab.config(command=lambda: set_mode(True))
        set_mode(False)

        foot = tk.Frame(card, bg=ZEBRA_ROW, highlightbackground=LINE, highlightthickness=1, padx=10, pady=8)
        foot.grid(row=8, column=0, sticky="ew")
        tk.Label(
            foot,
            text="Default Login:  stylist  /  Thread123!",
            bg=ZEBRA_ROW, fg=MUTED, font=("Segoe UI", 8),
        ).pack(side="left")

        pw_entry.bind("<Return>", submit_auth)
        user_entry.bind("<Return>", submit_auth)

        if not self.app.db_ready and self.app.db_error:
            error_lbl.config(text=f"MySQL not connected yet: {self.app.db_error}")


class DashboardView(tk.Frame):
    """Top-navbar + split master-detail workspace layout."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=PAGE_BG)
        self.app = app
        self.active_tab = "orders"
        self.search_var = tk.StringVar()
        self.status_filter_var = tk.StringVar(value="All Statuses")
        self.garment_filter_var = tk.StringVar(value="All Garments")
        self.customer_filter_var = tk.StringVar(value="All Customers")
        self._search_trace_id = None
        self._status_reset_id = None
        self._active_export_fn = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_top_navbar()
        self._build_metric_strip()
        self._build_workspace_shell()
        self.refresh_data()

    def cleanup(self):
        if self._search_trace_id is not None:
            try:
                self.search_var.trace_remove("write", self._search_trace_id)
            except tk.TclError:
                pass
            self._search_trace_id = None
        if self._status_reset_id is not None:
            try:
                self.after_cancel(self._status_reset_id)
            except tk.TclError:
                pass
            self._status_reset_id = None

    def flash_status(self, message, kind="success", duration_ms=4000):
        if self._status_reset_id is not None:
            try:
                self.after_cancel(self._status_reset_id)
            except tk.TclError:
                pass
            self._status_reset_id = None

        color_map = {"success": SUCCESS_GREEN, "error": ALERT_RED, "info": TEAL_PRIMARY}
        self.status_var.set(message)
        self.status_lbl.config(fg=color_map.get(kind, MUTED), font=("Segoe UI Semibold", 9))

        def reset():
            self._status_reset_id = None
            if not self.winfo_exists():
                return
            uname = self.app.current_user["username"] if self.app.current_user else "stylist"
            self.status_var.set(f"Connected to MySQL · Signed in as @{uname}")
            self.status_lbl.config(fg=MUTED, font=("Segoe UI", 9))

        self._status_reset_id = self.after(duration_ms, reset)

    def _build_top_navbar(self):
        navbar = tk.Frame(self, bg=NAV_DARK, height=58)
        navbar.grid(row=0, column=0, sticky="ew")
        navbar.grid_propagate(False)
        navbar.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(navbar, bg=NAV_DARK)
        brand.grid(row=0, column=0, sticky="w", padx=(24, 28), pady=12)
        tk.Label(
            brand, text="TL", bg=TEAL_PRIMARY, fg=WHITE,
            font=("Segoe UI Bold", 10), padx=7, pady=2,
        ).pack(side="left")
        tk.Label(
            brand, text="THREADLINE", bg=NAV_DARK, fg=WHITE,
            font=("Segoe UI Bold", 12), padx=10,
        ).pack(side="left")

        nav_tabs = tk.Frame(navbar, bg=NAV_DARK)
        nav_tabs.grid(row=0, column=1, sticky="w", pady=10)

        self.nav_buttons = {}
        specs = [
            ("orders", "Sales & POS"),
            ("garments", "Garment Catalog"),
            ("customers", "Clientele"),
        ]
        for key, label in specs:
            btn = tk.Button(
                nav_tabs,
                text=label,
                font=("Segoe UI Semibold", 9),
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=16,
                pady=7,
                command=lambda k=key: self.switch_tab(k),
            )
            btn.pack(side="left", padx=(0, 6))
            self.nav_buttons[key] = btn

        right_box = tk.Frame(navbar, bg=NAV_DARK)
        right_box.grid(row=0, column=2, sticky="e", padx=(12, 24), pady=12)

        uname = f"@{self.app.current_user['username']}" if self.app.current_user else "@stylist"
        tk.Label(
            right_box, text=uname, bg=NAV_DARK, fg="#9CA3AF", font=("Segoe UI Semibold", 9)
        ).pack(side="left", padx=(0, 12))

        tk.Button(
            right_box,
            text="Export CSV",
            bg=NAV_HOVER,
            fg=WHITE,
            activebackground="#374151",
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=5,
            command=self._trigger_export,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            right_box,
            text="Refresh",
            bg=NAV_HOVER,
            fg=WHITE,
            activebackground="#374151",
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=5,
            command=self.refresh_data,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            right_box,
            text="Sign Out",
            bg=ALERT_RED,
            fg=WHITE,
            activebackground="#991B1B",
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=5,
            command=self.app.show_auth_screen,
        ).pack(side="left")

    def _build_metric_strip(self):
        outer = tk.Frame(self, bg=PAGE_BG, padx=24, pady=14)
        outer.grid(row=1, column=0, sticky="ew")
        outer.grid_columnconfigure(0, weight=1)

        strip = tk.Frame(outer, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        strip.grid(row=0, column=0, sticky="ew")

        self.kpi_vars = {}
        kpis = [
            ("total_stock", "PIECES IN STOCK", TEAL_PRIMARY),
            ("low_stock", "LOW / OUT OF STOCK", ALERT_RED),
            ("total_revenue", "COMPLETED REVENUE", SUCCESS_GREEN),
            ("customers_count", "REGISTERED CLIENTS", INK),
        ]
        for idx, (key, label, col) in enumerate(kpis):
            strip.grid_columnconfigure(idx * 2, weight=1, uniform="metric")
            cell = tk.Frame(strip, bg=WHITE, padx=18, pady=10)
            cell.grid(row=0, column=idx * 2, sticky="ew")
            tk.Label(cell, text=label, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w")
            var = tk.StringVar(value="0")
            self.kpi_vars[key] = var
            tk.Label(cell, textvariable=var, bg=WHITE, fg=col, font=("Segoe UI Bold", 17)).pack(anchor="w", pady=(1, 0))

            if idx < len(kpis) - 1:
                tk.Frame(strip, bg=LINE, width=1).grid(row=0, column=idx * 2 + 1, sticky="ns", pady=8)

    def _build_workspace_shell(self):
        shell = tk.Frame(self, bg=PAGE_BG, padx=24)
        shell.grid(row=2, column=0, sticky="nsew")
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.content = tk.Frame(shell, bg=PAGE_BG)
        self.content.grid(row=0, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        footer = tk.Frame(self, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=24, pady=6)
        footer.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.status_var = tk.StringVar(value="Ready.")
        self.status_lbl = tk.Label(
            footer, textvariable=self.status_var, bg=WHITE, fg=MUTED, font=("Segoe UI", 9), anchor="w"
        )
        self.status_lbl.pack(side="left")

    def _trigger_export(self):
        if callable(self._active_export_fn):
            self._active_export_fn()

    def _export_rows_to_csv(self, default_name, headers, rows):
        if not rows:
            messagebox.showinfo("Nothing to Export", "There are no visible rows to export.")
            return
        path = filedialog.asksaveasfilename(
            parent=self.app,
            title="Export Table to CSV",
            defaultextension=".csv",
            initialfile=f"{default_name}_{date.today().isoformat()}.csv",
            filetypes=[("CSV Spreadsheet", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
            self.flash_status(f"Exported {len(rows)} row(s) to CSV.", kind="success")
        except OSError as err:
            messagebox.showerror("Export Failed", str(err), parent=self.app)

    def refresh_data(self, flash_msg=None, flash_kind="success"):
        if not self.app.current_user:
            return
        try:
            self.app.data = db.fetch_all(self.app.current_user["id"])
            total_stock = sum(int(g["stock_qty"]) for g in self.app.data["garments"])
            low_stock = sum(1 for g in self.app.data["garments"] if g["stock_status"] in ("Low Stock", "Out of Stock"))
            revenue = sum(o["total_amount"] for o in self.app.data["orders"] if o["status"] == "COMPLETED")

            self.kpi_vars["total_stock"].set(str(total_stock))
            self.kpi_vars["low_stock"].set(str(low_stock))
            self.kpi_vars["total_revenue"].set(f"${revenue:,.2f}")
            self.kpi_vars["customers_count"].set(str(len(self.app.data["customers"])))

            self.switch_tab(self.active_tab, preserve_filters=True)
            if flash_msg:
                self.flash_status(flash_msg, kind=flash_kind)
            elif self._status_reset_id is None:
                self.status_var.set(f"Connected to MySQL · Signed in as @{self.app.current_user['username']}")
                self.status_lbl.config(fg=MUTED, font=("Segoe UI", 9))
        except db.TrackerError as err:
            self.status_var.set(str(err))
            self.status_lbl.config(fg=ALERT_RED)

    def switch_tab(self, tab_key, preserve_filters=False):
        self.cleanup()
        if not preserve_filters:
            self.search_var.set("")
            self.status_filter_var.set("All Statuses")
            self.garment_filter_var.set("All Garments")
            self.customer_filter_var.set("All Customers")
        self.active_tab = tab_key

        for k, btn in self.nav_buttons.items():
            if k == tab_key:
                btn.config(bg=TEAL_PRIMARY, fg=WHITE, activebackground=TEAL_HOVER, activeforeground=WHITE)
            else:
                btn.config(bg=NAV_DARK, fg="#D1D5DB", activebackground=NAV_HOVER, activeforeground=WHITE)

        for w in self.content.winfo_children():
            w.destroy()

        if tab_key == "orders":
            self._render_orders_workspace()
        elif tab_key == "garments":
            self._render_garments_workspace()
        elif tab_key == "customers":
            self._render_customers_workspace()

    def _make_table(self, parent, cols, headings, col_specs=None, numeric_cols=()):
        container = tk.Frame(parent, bg=WHITE)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        tree = ttk.Treeview(container, columns=cols, show="headings", selectmode="browse")
        vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        tree.tag_configure("odd", background=ZEBRA_ROW)
        tree.tag_configure("even", background=WHITE)

        sort_state = {"col": None, "reverse": False}

        def sort_by(col_id):
            reverse = (sort_state["col"] == col_id) and (not sort_state["reverse"])
            sort_state["col"] = col_id
            sort_state["reverse"] = reverse

            items = [(tree.set(iid, col_id), iid) for iid in tree.get_children("")]

            def key_fn(pair):
                raw = (pair[0] or "").strip()
                if col_id in numeric_cols:
                    cleaned = raw.replace("$", "").replace(",", "")
                    try:
                        return (0, float(cleaned))
                    except ValueError:
                        return (1, 0.0)
                return (0, raw.lower())

            items.sort(key=key_fn, reverse=reverse)
            for index, (_val, iid) in enumerate(items):
                tree.move(iid, "", index)
                existing_tags = [t for t in tree.item(iid, "tags") if t not in ("odd", "even")]
                zebra = "odd" if index % 2 else "even"
                tree.item(iid, tags=tuple([zebra] + existing_tags))

            for c_name, h_label in zip(cols, headings):
                arrow = (" ▼" if reverse else " ▲") if c_name == col_id else ""
                tree.heading(c_name, text=f"{h_label}{arrow}")

        for idx, (c, h) in enumerate(zip(cols, headings)):
            if col_specs and idx < len(col_specs):
                width, minwidth, stretch, anchor = col_specs[idx]
            else:
                width, minwidth, stretch, anchor = (120, 60, True, "w")
            tree.heading(c, text=h, anchor=anchor, command=lambda col_name=c: sort_by(col_name))
            tree.column(c, width=width, minwidth=minwidth, stretch=stretch, anchor=anchor)

        tree.container = container
        return tree

    # ------------------------------------------------------------------
    # TAB 1: SALES & POS SPLIT WORKSPACE
    # ------------------------------------------------------------------
    def _render_orders_workspace(self):
        orders = self.app.data["orders"]
        garments = self.app.data["garments"]
        customers = self.app.data["customers"]

        split = tk.Frame(self.content, bg=PAGE_BG)
        split.grid(row=0, column=0, sticky="nsew")
        split.grid_columnconfigure(0, weight=68, uniform="ws")
        split.grid_columnconfigure(1, weight=32, uniform="ws")
        split.grid_rowconfigure(0, weight=1)

        left_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_card.grid_columnconfigure(0, weight=1)
        left_card.grid_rowconfigure(2, weight=1)

        hdr = tk.Frame(left_card, bg=WHITE, padx=14, pady=12)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        tk.Label(hdr, text="Order Ledger", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w", padx=(0, 12)
        )
        search_e = tk.Entry(
            hdr, textvariable=self.search_var, font=("Segoe UI", 9),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", ipady=4, padx=(0, 8))

        status_cb = ttk.Combobox(
            hdr, textvariable=self.status_filter_var,
            values=["All Statuses", "COMPLETED", "RESERVED", "RETURNED"], state="readonly", width=15,
        )
        status_cb.grid(row=0, column=2)

        low_items = [g for g in garments if g["stock_status"] in ("Low Stock", "Out of Stock")]
        if low_items:
            summary = ", ".join(f"{g['item_code']} ({g['stock_qty']} left)" for g in low_items[:4])
            banner = tk.Frame(left_card, bg=ALERT_BG, padx=14, pady=6)
            banner.grid(row=1, column=0, sticky="ew")
            tk.Label(
                banner,
                text=f"Restock Alert: {summary}",
                bg=ALERT_BG, fg=ALERT_RED, font=("Segoe UI Semibold", 8),
            ).pack(anchor="w")
        else:
            tk.Frame(left_card, bg=LINE, height=1).grid(row=1, column=0, sticky="ew")

        cols = ("id", "garment", "customer", "qty", "total_amount", "order_date", "status", "notes")
        headings = ["#", "Garment [Code · Size]", "Client", "Qty", "Total", "Date", "Status", "Notes"]
        col_specs = [
            (38, 32, False, "w"),
            (195, 130, True, "w"),
            (135, 95, True, "w"),
            (42, 36, False, "center"),
            (78, 68, False, "e"),
            (85, 78, False, "w"),
            (88, 78, False, "w"),
            (120, 80, True, "w"),
        ]
        tree = self._make_table(
            left_card, cols, headings, col_specs=col_specs,
            numeric_cols=("id", "qty", "total_amount"),
        )
        tree.tag_configure("reserved", background=WARN_BG, foreground=WARN_AMBER)
        tree.tag_configure("returned", background=ALERT_BG, foreground=ALERT_RED)
        tree.tag_configure("completed", foreground=SUCCESS_GREEN)
        tree.container.grid(row=2, column=0, sticky="nsew")

        visible_rows_cache = []

        def populate(*_):
            if not tree.winfo_exists():
                return
            try:
                visible_rows_cache.clear()
                q = self.search_var.get().strip().lower()
                st = self.status_filter_var.get()
                for row in tree.get_children():
                    tree.delete(row)
                idx = 0
                for o in orders:
                    if st != "All Statuses" and o["status"] != st:
                        continue
                    hay = (
                        f"{o['item_code']} {o['garment_name']} {o['size']} {o['color']} "
                        f"{o['customer_name']} {o['customer_tier']} {o.get('notes') or ''}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if o["status"] == "RESERVED":
                        row_tags.append("reserved")
                    elif o["status"] == "RETURNED":
                        row_tags.append("returned")
                    else:
                        row_tags.append("completed")

                    vals = [
                        o["id"],
                        f"{o['garment_name']} [{o['item_code']} · {o['size']}]",
                        o["customer_name"],
                        o["qty"],
                        f"${o['total_amount']:,.2f}",
                        o["order_date"],
                        o["status"],
                        o["notes"] or "—",
                    ]
                    tree.insert("", "end", iid=str(o["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("threadline_orders", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        status_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        act_bar = tk.Frame(left_card, bg=ZEBRA_ROW, highlightbackground=LINE, highlightthickness=1, padx=12, pady=8)
        act_bar.grid(row=3, column=0, sticky="ew")

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Order", "Select an order row first.")
                return None
            return next((x for x in orders if str(x["id"]) == sel[0]), None)

        def on_complete():
            ord_obj = get_sel()
            if not ord_obj:
                return
            if ord_obj["status"] != "RESERVED":
                messagebox.showinfo("Not Reserved", "Only RESERVED orders can be marked completed.")
                return
            try:
                db.complete_reserved_order(self.app.current_user["id"], ord_obj["id"])
                self.refresh_data(
                    flash_msg=f"Completed order #{ord_obj['id']} (${ord_obj['total_amount']:,.2f}).",
                    flash_kind="success",
                )
            except db.TrackerError as err:
                messagebox.showerror("Error", str(err))

        def on_return():
            ord_obj = get_sel()
            if not ord_obj:
                return
            if ord_obj["status"] == "RETURNED":
                messagebox.showinfo("Already Returned", "This order is already returned and restocked.")
                return
            if messagebox.askyesno(
                "Return & Restock",
                f"Return '{ord_obj['garment_name']}' (Qty: {ord_obj['qty']}) and restore stock?",
            ):
                try:
                    db.return_order(self.app.current_user["id"], ord_obj["id"])
                    self.refresh_data(
                        flash_msg=f"Returned '{ord_obj['garment_name']}' (+{ord_obj['qty']} stock).",
                        flash_kind="success",
                    )
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        def on_edit():
            ord_obj = get_sel()
            if ord_obj:
                open_edit_notes_modal(self.app, self.app, ord_obj)

        def on_del():
            ord_obj = get_sel()
            if ord_obj and messagebox.askyesno("Delete Order", "Delete selected order record?"):
                try:
                    db.delete_order(self.app.current_user["id"], ord_obj["id"])
                    self.refresh_data(flash_msg="Deleted order record.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_edit())
        ttk.Button(act_bar, text="Complete Pickup", style="Primary.TButton", command=on_complete).pack(side="left")
        ttk.Button(act_bar, text="Return & Restock", command=on_return).pack(side="left", padx=(6, 0))
        ttk.Button(act_bar, text="Edit Notes", command=on_edit).pack(side="left", padx=(6, 0))
        ttk.Button(act_bar, text="Delete", style="Danger.TButton", command=on_del).pack(side="right")

        # --- RIGHT PANE: Embedded POS Checkout Drawer ---
        pos_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=18, pady=16)
        pos_card.grid(row=0, column=1, sticky="nsew")
        pos_card.grid_columnconfigure(0, weight=1)

        tk.Label(pos_card, text="Quick POS Checkout", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(
            pos_card, text="Ring up a sale or reserve an item for fitting",
            bg=WHITE, fg=MUTED, font=("Segoe UI", 8),
        ).grid(row=1, column=0, sticky="w", pady=(2, 12))

        in_stock = [g for g in garments if int(g["stock_qty"]) > 0]
        if not in_stock or not customers:
            tk.Label(
                pos_card,
                text="Add at least one in-stock garment and one client to process orders.",
                bg=ZEBRA_ROW, fg=MUTED, font=("Segoe UI", 9), wraplength=260, padx=12, pady=16,
            ).grid(row=2, column=0, sticky="ew")
            return

        g_map = {
            f"{g['item_code']} · {g['name']} ({g['size']}) — ${g['unit_price']:.2f} [{g['stock_qty']}]": g
            for g in in_stock
        }
        c_map = {f"{c['code_no']} · {c['full_name']}": c for c in customers}

        tk.Label(pos_card, text="GARMENT", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=2, column=0, sticky="w")
        g_cb = ttk.Combobox(pos_card, values=list(g_map.keys()), state="readonly")
        g_cb.set(next(iter(g_map)))
        g_cb.grid(row=3, column=0, sticky="ew", pady=(2, 10))

        tk.Label(pos_card, text="CLIENT", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=4, column=0, sticky="w")
        c_cb = ttk.Combobox(pos_card, values=list(c_map.keys()), state="readonly")
        c_cb.set(next(iter(c_map)))
        c_cb.grid(row=5, column=0, sticky="ew", pady=(2, 10))

        row_mid = tk.Frame(pos_card, bg=WHITE)
        row_mid.grid(row=6, column=0, sticky="ew", pady=(0, 10))
        row_mid.grid_columnconfigure(0, weight=1)
        row_mid.grid_columnconfigure(1, weight=2)

        tk.Label(row_mid, text="QTY", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        tk.Label(row_mid, text="ORDER TYPE", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w", padx=(8, 0))

        qty_e = ttk.Entry(row_mid, width=8)
        qty_e.insert(0, "1")
        qty_e.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        status_pos_cb = ttk.Combobox(row_mid, values=["COMPLETED", "RESERVED"], state="readonly")
        status_pos_cb.set("COMPLETED")
        status_pos_cb.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        tk.Label(pos_card, text="ORDER DATE (YYYY-MM-DD)", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=7, column=0, sticky="w")
        date_e = ttk.Entry(pos_card)
        date_e.insert(0, date.today().isoformat())
        date_e.grid(row=8, column=0, sticky="ew", pady=(2, 10))

        tk.Label(pos_card, text="NOTES / ALTERATIONS", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=9, column=0, sticky="w")
        notes_e = ttk.Entry(pos_card)
        notes_e.grid(row=10, column=0, sticky="ew", pady=(2, 12))

        total_box = tk.Frame(pos_card, bg=TABLE_HEAD_BG, padx=12, pady=10)
        total_box.grid(row=11, column=0, sticky="ew", pady=(0, 12))
        tk.Label(total_box, text="ORDER TOTAL", bg=TABLE_HEAD_BG, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(side="left")
        total_val_lbl = tk.Label(total_box, text="$0.00", bg=TABLE_HEAD_BG, fg=INK, font=("Segoe UI Bold", 13))
        total_val_lbl.pack(side="right")

        def recalc_pos(*_):
            g_obj = g_map.get(g_cb.get())
            if not g_obj:
                return
            try:
                q = max(0, int(qty_e.get().strip()))
            except ValueError:
                q = 0
            total_val_lbl.config(text=f"${g_obj['unit_price'] * q:,.2f}")

        g_cb.bind("<<ComboboxSelected>>", recalc_pos)
        qty_e.bind("<KeyRelease>", recalc_pos)
        recalc_pos()

        def submit_pos():
            try:
                g_obj = g_map[g_cb.get()]
                c_obj = c_map[c_cb.get()]
                db.create_order(
                    self.app.current_user["id"],
                    g_obj["id"],
                    c_obj["id"],
                    qty_e.get(),
                    date_e.get(),
                    status_pos_cb.get(),
                    notes_e.get(),
                )
                self.refresh_data(
                    flash_msg=f"Processed {status_pos_cb.get().lower()} order for {c_obj['full_name']}.",
                    flash_kind="success",
                )
            except db.TrackerError as err:
                messagebox.showerror("Order Error", str(err))

        tk.Button(
            pos_card,
            text="Process Order",
            bg=TEAL_PRIMARY,
            fg=WHITE,
            activebackground=TEAL_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Bold", 10),
            pady=9,
            command=submit_pos,
        ).grid(row=12, column=0, sticky="ew")

    # ------------------------------------------------------------------
    # TAB 2: GARMENT CATALOG SPLIT WORKSPACE
    # ------------------------------------------------------------------
    def _render_garments_workspace(self):
        garments = self.app.data["garments"]

        split = tk.Frame(self.content, bg=PAGE_BG)
        split.grid(row=0, column=0, sticky="nsew")
        split.grid_columnconfigure(0, weight=68, uniform="ws")
        split.grid_columnconfigure(1, weight=32, uniform="ws")
        split.grid_rowconfigure(0, weight=1)

        left_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_card.grid_columnconfigure(0, weight=1)
        left_card.grid_rowconfigure(2, weight=1)

        hdr = tk.Frame(left_card, bg=WHITE, padx=14, pady=12)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        tk.Label(hdr, text="Garment Catalog", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w", padx=(0, 12)
        )
        search_e = tk.Entry(
            hdr, textvariable=self.search_var, font=("Segoe UI", 9),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", ipady=4, padx=(0, 8))

        filter_cb = ttk.Combobox(
            hdr,
            textvariable=self.garment_filter_var,
            values=["All Garments", "In Stock", "Low Stock", "Out of Stock"] + CATEGORIES,
            state="readonly",
            width=16,
        )
        filter_cb.grid(row=0, column=2)

        tk.Frame(left_card, bg=LINE, height=1).grid(row=1, column=0, sticky="ew")

        cols = ("id", "item_code", "name", "category", "size", "color", "unit_price", "stock_qty", "stock_status")
        headings = ["#", "SKU", "Garment Name", "Category", "Size", "Color", "Price", "Stock", "Status"]
        col_specs = [
            (38, 32, False, "w"),
            (80, 70, False, "w"),
            (205, 130, True, "w"),
            (88, 72, False, "w"),
            (62, 50, False, "center"),
            (82, 65, False, "w"),
            (76, 65, False, "e"),
            (58, 48, False, "center"),
            (95, 80, False, "w"),
        ]
        tree = self._make_table(
            left_card, cols, headings, col_specs=col_specs,
            numeric_cols=("id", "unit_price", "stock_qty"),
        )
        tree.tag_configure("out_of_stock", background=ALERT_BG, foreground=ALERT_RED)
        tree.tag_configure("low_stock", background=WARN_BG, foreground=WARN_AMBER)
        tree.tag_configure("in_stock", foreground=SUCCESS_GREEN)
        tree.container.grid(row=2, column=0, sticky="nsew")

        visible_rows_cache = []

        def populate(*_):
            if not tree.winfo_exists():
                return
            try:
                visible_rows_cache.clear()
                q = self.search_var.get().strip().lower()
                flt = self.garment_filter_var.get()
                for row in tree.get_children():
                    tree.delete(row)
                idx = 0
                for g in garments:
                    if flt in ("In Stock", "Low Stock", "Out of Stock") and g["stock_status"] != flt:
                        continue
                    if flt in CATEGORIES and g["category"] != flt:
                        continue
                    hay = (
                        f"{g['item_code']} {g['name']} {g['category']} "
                        f"{g['size']} {g['color']} {g['stock_status']}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if g["stock_status"] == "Out of Stock":
                        row_tags.append("out_of_stock")
                    elif g["stock_status"] == "Low Stock":
                        row_tags.append("low_stock")
                    else:
                        row_tags.append("in_stock")

                    vals = [
                        g["id"],
                        g["item_code"],
                        g["name"],
                        g["category"],
                        g["size"],
                        g["color"],
                        f"${g['unit_price']:,.2f}",
                        g["stock_qty"],
                        g["stock_status"],
                    ]
                    tree.insert("", "end", iid=str(g["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("threadline_catalog", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        filter_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        act_bar = tk.Frame(left_card, bg=ZEBRA_ROW, highlightbackground=LINE, highlightthickness=1, padx=12, pady=8)
        act_bar.grid(row=3, column=0, sticky="ew")

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Garment", "Select a garment row first.")
                return None
            return next((x for x in garments if str(x["id"]) == sel[0]), None)

        def on_edit():
            item = get_sel()
            if item:
                open_garment_modal(self.app, self.app, edit_garment=item)

        def on_del():
            item = get_sel()
            if item and messagebox.askyesno("Delete Garment", f"Delete '{item['name']}'?"):
                try:
                    db.delete_garment(self.app.current_user["id"], item["id"])
                    self.refresh_data(flash_msg=f"Deleted '{item['name']}'.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_edit())
        ttk.Button(act_bar, text="Edit Garment / Restock", style="Primary.TButton", command=on_edit).pack(side="left")
        ttk.Button(act_bar, text="Delete", style="Danger.TButton", command=on_del).pack(side="right")

        # --- RIGHT PANE: Add Garment Side Form ---
        add_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=18, pady=16)
        add_card.grid(row=0, column=1, sticky="nsew")
        add_card.grid_columnconfigure(0, weight=1)

        tk.Label(add_card, text="Add New Garment", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(
            add_card, text="Register a new style, size & initial stock",
            bg=WHITE, fg=MUTED, font=("Segoe UI", 8),
        ).grid(row=1, column=0, sticky="w", pady=(2, 12))

        existing_codes = [g["item_code"] for g in garments]

        row_top = tk.Frame(add_card, bg=WHITE)
        row_top.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        row_top.grid_columnconfigure(0, weight=1)
        row_top.grid_columnconfigure(1, weight=1)

        tk.Label(row_top, text="CATEGORY", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        tk.Label(row_top, text="SKU CODE", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w", padx=(8, 0))

        cat_cb = ttk.Combobox(row_top, values=CATEGORIES, state="readonly")
        cat_cb.set("Tops")
        cat_cb.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        code_e = ttk.Entry(row_top)
        code_e.insert(0, _suggest_next_code(existing_codes, "TOP", 101, 3))
        code_e.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        def sync_code(_=None):
            curr = code_e.get().strip().upper()
            known_prefixes = tuple(f"{p}-" for p in CATEGORY_PREFIX.values())
            if not curr or curr.startswith(known_prefixes):
                prefix = CATEGORY_PREFIX.get(cat_cb.get(), "ITM")
                start_map = {"TOP": 101, "BTM": 201, "OUT": 301, "DRS": 401, "FTW": 501, "ACC": 601}
                code_e.delete(0, "end")
                code_e.insert(0, _suggest_next_code(existing_codes, prefix, start_map.get(prefix, 101), 3))

        cat_cb.bind("<<ComboboxSelected>>", sync_code)

        tk.Label(add_card, text="GARMENT NAME", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=3, column=0, sticky="w")
        name_e = ttk.Entry(add_card)
        name_e.grid(row=4, column=0, sticky="ew", pady=(2, 8))

        row_sc = tk.Frame(add_card, bg=WHITE)
        row_sc.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        row_sc.grid_columnconfigure(0, weight=1)
        row_sc.grid_columnconfigure(1, weight=1)

        tk.Label(row_sc, text="SIZE", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        tk.Label(row_sc, text="COLOR / WASH", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w", padx=(8, 0))

        size_cb = ttk.Combobox(row_sc, values=SIZES)
        size_cb.set("M")
        size_cb.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        color_e = ttk.Entry(row_sc)
        color_e.insert(0, "Black")
        color_e.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        row_ps = tk.Frame(add_card, bg=WHITE)
        row_ps.grid(row=6, column=0, sticky="ew", pady=(0, 14))
        row_ps.grid_columnconfigure(0, weight=1)
        row_ps.grid_columnconfigure(1, weight=1)

        tk.Label(row_ps, text="UNIT PRICE ($)", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        tk.Label(row_ps, text="INITIAL STOCK", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w", padx=(8, 0))

        price_e = ttk.Entry(row_ps)
        price_e.insert(0, "35.00")
        price_e.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        stock_e = ttk.Entry(row_ps)
        stock_e.insert(0, "10")
        stock_e.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        def submit_garment():
            try:
                added_name = name_e.get().strip()
                db.add_garment(
                    self.app.current_user["id"],
                    code_e.get(),
                    name_e.get(),
                    cat_cb.get(),
                    size_cb.get(),
                    color_e.get(),
                    price_e.get(),
                    stock_e.get(),
                    3,
                )
                self.refresh_data(flash_msg=f"Added '{added_name}' to catalog.", flash_kind="success")
            except db.TrackerError as err:
                messagebox.showerror("Error", str(err))

        tk.Button(
            add_card,
            text="Save to Catalog",
            bg=TEAL_PRIMARY,
            fg=WHITE,
            activebackground=TEAL_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Bold", 10),
            pady=9,
            command=submit_garment,
        ).grid(row=7, column=0, sticky="ew")

    # ------------------------------------------------------------------
    # TAB 3: CLIENTELE SPLIT WORKSPACE
    # ------------------------------------------------------------------
    def _render_customers_workspace(self):
        customers = self.app.data["customers"]

        split = tk.Frame(self.content, bg=PAGE_BG)
        split.grid(row=0, column=0, sticky="nsew")
        split.grid_columnconfigure(0, weight=68, uniform="ws")
        split.grid_columnconfigure(1, weight=32, uniform="ws")
        split.grid_rowconfigure(0, weight=1)

        left_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_card.grid_columnconfigure(0, weight=1)
        left_card.grid_rowconfigure(2, weight=1)

        hdr = tk.Frame(left_card, bg=WHITE, padx=14, pady=12)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)

        tk.Label(hdr, text="Client Directory", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w", padx=(0, 12)
        )
        search_e = tk.Entry(
            hdr, textvariable=self.search_var, font=("Segoe UI", 9),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", ipady=4, padx=(0, 8))

        filter_cb = ttk.Combobox(
            hdr,
            textvariable=self.customer_filter_var,
            values=["All Customers", "With Orders", "No Orders Yet"],
            state="readonly",
            width=16,
        )
        filter_cb.grid(row=0, column=2)

        tk.Frame(left_card, bg=LINE, height=1).grid(row=1, column=0, sticky="ew")

        cols = ("id", "code_no", "full_name", "customer_tier", "contact", "email", "total_orders", "total_spent")
        headings = ["#", "Code", "Client Name", "Tier", "Phone", "Email", "Orders", "Lifetime Spend"]
        col_specs = [
            (38, 32, False, "w"),
            (80, 68, False, "w"),
            (165, 120, True, "w"),
            (125, 95, False, "w"),
            (110, 90, False, "w"),
            (155, 110, True, "w"),
            (62, 50, False, "center"),
            (95, 80, False, "e"),
        ]
        tree = self._make_table(
            left_card, cols, headings, col_specs=col_specs,
            numeric_cols=("id", "total_orders", "total_spent"),
        )
        tree.tag_configure("vip", foreground=TEAL_TEXT)
        tree.container.grid(row=2, column=0, sticky="nsew")

        visible_rows_cache = []

        def populate(*_):
            if not tree.winfo_exists():
                return
            try:
                visible_rows_cache.clear()
                q = self.search_var.get().strip().lower()
                flt = self.customer_filter_var.get()
                for row in tree.get_children():
                    tree.delete(row)
                idx = 0
                for c in customers:
                    ord_cnt = int(c["total_orders"] or 0)
                    if flt == "With Orders" and ord_cnt <= 0:
                        continue
                    if flt == "No Orders Yet" and ord_cnt > 0:
                        continue
                    hay = (
                        f"{c['code_no']} {c['full_name']} {c['customer_tier']} "
                        f"{c.get('contact') or ''} {c.get('email') or ''}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if ord_cnt > 0:
                        row_tags.append("vip")

                    vals = [
                        c["id"],
                        c["code_no"],
                        c["full_name"],
                        c["customer_tier"],
                        c.get("contact") or "—",
                        c.get("email") or "—",
                        c["total_orders"],
                        f"${c['total_spent']:,.2f}",
                    ]
                    tree.insert("", "end", iid=str(c["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("threadline_clients", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        filter_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        act_bar = tk.Frame(left_card, bg=ZEBRA_ROW, highlightbackground=LINE, highlightthickness=1, padx=12, pady=8)
        act_bar.grid(row=3, column=0, sticky="ew")

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Client", "Select a client row first.")
                return None
            return next((x for x in customers if str(x["id"]) == sel[0]), None)

        def on_history():
            c = get_sel()
            if c:
                open_customer_history_modal(self.app, self.app, c)

        def on_edit():
            c = get_sel()
            if c:
                open_customer_modal(self.app, self.app, edit_customer=c)

        def on_del():
            c = get_sel()
            if c and messagebox.askyesno("Delete Client", f"Delete client '{c['full_name']}'?"):
                try:
                    db.delete_customer(self.app.current_user["id"], c["id"])
                    self.refresh_data(flash_msg=f"Deleted client '{c['full_name']}'.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_history())
        ttk.Button(act_bar, text="Purchase History", style="Primary.TButton", command=on_history).pack(side="left")
        ttk.Button(act_bar, text="Edit Client", command=on_edit).pack(side="left", padx=(6, 0))
        ttk.Button(act_bar, text="Delete", style="Danger.TButton", command=on_del).pack(side="right")

        # --- RIGHT PANE: Add Client Side Form ---
        add_card = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=18, pady=16)
        add_card.grid(row=0, column=1, sticky="nsew")
        add_card.grid_columnconfigure(0, weight=1)

        tk.Label(add_card, text="Register New Client", bg=WHITE, fg=INK, font=("Segoe UI Bold", 12)).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(
            add_card, text="Create a shopper profile for orders & fittings",
            bg=WHITE, fg=MUTED, font=("Segoe UI", 8),
        ).grid(row=1, column=0, sticky="w", pady=(2, 12))

        existing_codes = [c["code_no"] for c in customers]

        row_ct = tk.Frame(add_card, bg=WHITE)
        row_ct.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        row_ct.grid_columnconfigure(0, weight=1)
        row_ct.grid_columnconfigure(1, weight=2)

        tk.Label(row_ct, text="CLIENT CODE", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        tk.Label(row_ct, text="TIER", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w", padx=(8, 0))

        code_e = ttk.Entry(row_ct)
        code_e.insert(0, _suggest_next_code(existing_codes, "CUST", 1, 2))
        code_e.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        tier_cb = ttk.Combobox(
            row_ct, values=["Regular", "VIP Member", "Boutique Reseller", "Stylist Partner"]
        )
        tier_cb.set("Regular")
        tier_cb.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        tk.Label(add_card, text="FULL NAME", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=3, column=0, sticky="w")
        name_e = ttk.Entry(add_card)
        name_e.grid(row=4, column=0, sticky="ew", pady=(2, 8))

        tk.Label(add_card, text="PHONE NUMBER", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=5, column=0, sticky="w")
        cnt_e = ttk.Entry(add_card)
        cnt_e.grid(row=6, column=0, sticky="ew", pady=(2, 8))

        tk.Label(add_card, text="EMAIL ADDRESS", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=7, column=0, sticky="w")
        email_e = ttk.Entry(add_card)
        email_e.grid(row=8, column=0, sticky="ew", pady=(2, 14))

        def submit_client():
            try:
                added_name = name_e.get().strip()
                db.add_customer(
                    self.app.current_user["id"],
                    code_e.get(),
                    name_e.get(),
                    tier_cb.get(),
                    cnt_e.get(),
                    email_e.get(),
                )
                self.refresh_data(flash_msg=f"Registered client '{added_name}'.", flash_kind="success")
            except db.TrackerError as err:
                messagebox.showerror("Error", str(err))

        tk.Button(
            add_card,
            text="Save Client Profile",
            bg=TEAL_PRIMARY,
            fg=WHITE,
            activebackground=TEAL_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Bold", 10),
            pady=9,
            command=submit_client,
        ).grid(row=9, column=0, sticky="ew")