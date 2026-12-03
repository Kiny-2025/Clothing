import csv
from datetime import date, timedelta
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import db

# --- Warm Vintage Library Palette ---
ESPRESSO_DARK = "#2B211D"      # Deep espresso brown-black
WALNUT_BROWN = "#6D4730"       # Rich saddle / walnut brown
WALNUT_DARK = "#543523"        # Darker walnut for hover states
TERRACOTTA = "#A84B22"         # Burnt terracotta / rust orange
TERRACOTTA_HOVER = "#8B3B18"   # Deeper terracotta for hover states
PARCHMENT = "#DFD2B8"          # Warm parchment / oatmeal cream
OLIVE_MOSS = "#8F8F56"         # Earthy olive moss green
OLIVE_DARK = "#737342"         # Deeper olive for hover states

# --- Harmonized Surface, Text & Status Colors ---
PAGE_BG = "#F5EFE4"            # Soft ivory-parchment canvas
WHITE = "#FFFDF9"              # Warm paper white for cards & inputs
ZEBRA_ROW = "#FAF6EE"          # Subtle warm alternating table row
TABLE_HEAD_BG = "#EFE7D8"      # Warm parchment table header
INPUT_BG = "#FBF8F2"           # Soft cream input background
INK = ESPRESSO_DARK            # High-contrast dark espresso text
MUTED = "#6E6158"              # Warm taupe-brown secondary text
LINE = "#D8CBB3"               # Parchment border line
PILL_BG = "#EDE4D3"            # Soft cream hover/badge fill

ALERT_BG = "#FBECE8"           # Warm rust-tinted alert surface
ALERT_BORDER = "#E4B2A4"       # Warm terracotta alert border
ALERT_RED = "#9E2A1C"          # Deep brick crimson for overdue/danger
SUCCESS_GREEN = "#5E6932"      # Deep olive-moss for returned/success
WARN_BG = "#F9F1DF"            # Warm amber-cream for maintenance
WARN_AMBER = "#9A5B13"         # Warm ochre-amber text

# --- Pixel-Art Lex (Login Page Mascot) ---
LEX_PALETTE = {
    "G": "#22D900",  # Bright bookworm green
    "D": "#0E7A00",  # Dark green outline
    "B": "#9C7125",  # Brown glasses frame
    "W": "#FFFFFF",  # Eyes & teeth
    "K": "#111111",  # Pupils
    "S": "#A6A6A6",  # Smile crease
    "R": "#E82415",  # Red bowtie / collar
}

LEX_FRAME_A = [
    "............BB............",
    "...........BBBB...........",
    "...........BWWB...........",
    "..........DBWWBB...BB.....",
    ".........DGBWWBBBBWB......",
    "........DGGBWKBBGGBWB.....",
    ".......BGGGBWKBBGGBWBD....",
    "......BBDWGBWKBBGGGGGBD...",
    "......BDWSGBWWBGGGGGGGD...",
    "......BDWWSBBBBGGGGGGGGD..",
    ".......DWWWSGGGGGGGGGGGD..",
    ".......DDWWGGGGGGGGGGGGD..",
    "........DGGGGGGGGGGGGGGD..",
    "........DGGGGGGGGGGGGGGD..",
    ".........DGGGGGGGGGGGGD...",
    "..........DGGGGGGGGGGD....",
    "...........DGGGGGGDDD.....",
    "............DGGGGGD.......",
    "............DRGGGGD.......",
    "............DRRRRRD.......",
    "...........DGGGGGGD.......",
    ".....DD...DGGGGGGGGD......",
    "....DGGDDDGGGGGGGGGGD.....",
    "...DGGGGGDGGGGGGGGGGD.....",
    "....DGGGGDGGGGGGGGGGD.....",
    "......DGGDGGGGGGGGGGD.....",
    "......DGGDGGGGGGGGGGD.....",
    ".......DDDDDDDDDDDDD......",
]

LEX_FRAME_B = [
    "..............BB............",
    ".............BBBB...........",
    ".............BWWB...........",
    "............DBWWBB...BB.....",
    "...........DGBWWBBBBWB......",
    "..........DGGBWKBBGGBWB.....",
    ".........BGGGBWKBBGGBWBD....",
    "........BBDWGBWKBBGGGGGBD...",
    "........BDWSGBWWBGGGGGGGD...",
    "........BDWWSBBBBGGGGGGGGD..",
    ".........DWWWSGGGGGGGGGGGD..",
    ".........DDWWGGGGGGGGGGGGD..",
    "..........DGGGGGGGGGGGGGGD..",
    "..........DGGGGGGGGGGGGGGD..",
    "...........DGGGGGGGGGGGGD...",
    "............DGGGGGGGGGGD....",
    ".............DGGGGGGDDD.....",
    "..............DGGGGGD.......",
    "..............DRGGGGD.......",
    "..............DRRRRRD.......",
    ".............DGGGGGGD.......",
    "..DDD.......DGGGGGGGGD......",
    ".DGGGDDDD..DGGGGGGGGGGD.....",
    "DGGGGGGGGDDGGGGGGGGGGGD.....",
    ".DDDDDDDDGGGGGGGGGGGGGD.....",
    "........DGGGGGGGGGGGGGD.....",
    ".........DDDDDDDDDDDDD......",
    "............................",
]


def _draw_lex_sprite(canvas, x, y, frame_rows, scale=2):
    """Render pixel-art Lex onto a Tkinter Canvas at top-left (x, y)."""
    canvas.delete("lex")
    for r_idx, row in enumerate(frame_rows):
        y1 = y + r_idx * scale
        y2 = y1 + scale
        c_idx = 0
        n_cols = len(row)
        while c_idx < n_cols:
            ch = row[c_idx]
            if ch == ".":
                c_idx += 1
                continue
            run_end = c_idx + 1
            while run_end < n_cols and row[run_end] == ch:
                run_end += 1
            color = LEX_PALETTE.get(ch)
            if color:
                canvas.create_rectangle(
                    x + c_idx * scale,
                    y1,
                    x + run_end * scale,
                    y2,
                    fill=color,
                    outline="",
                    tags=("lex",),
                )
            c_idx = run_end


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


def _draw_quill_book_icon(canvas):
    """Draw the open-book & feather-quill emblem inside the brand badge."""
    canvas.delete("emblem")

    canvas.create_polygon(
        4, 28, 5, 25.5, 11, 24, 17, 26, 18, 28, 16, 29, 10, 27, 5, 29,
        fill=PARCHMENT, outline="", smooth=True, tags="emblem",
    )
    canvas.create_polygon(
        18, 28, 19, 26, 25, 24, 31, 25.5, 32, 28, 31, 29, 26, 27, 20, 29,
        fill=PARCHMENT, outline="", smooth=True, tags="emblem",
    )

    canvas.create_line(
        6, 23, 12, 21.5, 17.2, 25,
        fill=WHITE, width=1.5, smooth=True, tags="emblem",
    )
    canvas.create_line(
        18.8, 25, 24, 21.5, 30, 23,
        fill=WHITE, width=1.5, smooth=True, tags="emblem",
    )

    canvas.create_polygon(
        18.0, 24.2, 18.2, 19.0, 21.6, 21.0,
        fill=WHITE, outline="", tags="emblem",
    )
    canvas.create_oval(
        18.8, 20.3, 20.0, 21.5,
        fill=ESPRESSO_DARK, outline="", tags="emblem",
    )

    canvas.create_line(
        18.4, 18.2, 22.2, 20.4,
        fill=PARCHMENT, width=2, tags="emblem",
    )

    canvas.create_polygon(
        20.2, 18.0,
        19.4, 14.4,
        21.4, 10.8,
        24.6, 7.2,
        31.2, 3.8,
        29.6, 9.4,
        27.0, 13.4,
        24.0, 16.4,
        21.6, 18.8,
        fill=WHITE, outline="", smooth=True, tags="emblem",
    )

    canvas.create_line(
        20.9, 18.1, 24.6, 11.4, 30.0, 5.0,
        fill=ESPRESSO_DARK, width=1.3, smooth=True, tags="emblem",
    )
    canvas.create_line(
        20.8, 13.4, 22.9, 12.7,
        fill=ESPRESSO_DARK, width=1.1, tags="emblem",
    )
    canvas.create_line(
        27.1, 12.1, 25.1, 11.7,
        fill=ESPRESSO_DARK, width=1.1, tags="emblem",
    )


def apply_styles(root):
    try:
        root.title("BookMarked — Borrowing & Return Tracker")
    except tk.TclError:
        pass

    style = ttk.Style(root)
    style.theme_use("clam")

    root.option_add("*TCombobox*Listbox.background", WHITE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", WALNUT_BROWN)
    root.option_add("*TCombobox*Listbox.selectForeground", WHITE)

    style.configure(
        "TButton",
        font=("Segoe UI", 10),
        padding=(12, 8),
        background=WHITE,
        foreground=INK,
        bordercolor=LINE,
        borderwidth=1,
        relief="solid",
    )
    style.map("TButton", background=[("active", PILL_BG)])

    style.configure(
        "Small.TButton",
        font=("Segoe UI Semibold", 8),
        padding=(8, 4),
        background=PILL_BG,
        foreground=ESPRESSO_DARK,
        borderwidth=0,
    )
    style.map("Small.TButton", background=[("active", PARCHMENT)])

    style.configure(
        "Primary.TButton",
        font=("Segoe UI Semibold", 10),
        padding=(14, 8),
        background=TERRACOTTA,
        foreground=WHITE,
        borderwidth=0,
    )
    style.map("Primary.TButton", background=[("active", TERRACOTTA_HOVER)])

    style.configure(
        "Danger.TButton",
        font=("Segoe UI Semibold", 10),
        padding=(12, 8),
        background=WHITE,
        foreground=ALERT_RED,
        bordercolor=ALERT_BORDER,
        borderwidth=1,
        relief="solid",
    )
    style.map("Danger.TButton", background=[("active", ALERT_BG)])

    style.configure(
        "TCombobox",
        font=("Segoe UI", 10),
        padding=5,
        fieldbackground=WHITE,
        background=PILL_BG,
        foreground=INK,
        bordercolor=LINE,
        arrowcolor=WALNUT_BROWN,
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
    )

    style.configure(
        "Treeview",
        rowheight=34,
        font=("Segoe UI", 10),
        background=WHITE,
        fieldbackground=WHITE,
        foreground=INK,
        borderwidth=0,
    )
    style.map(
        "Treeview",
        background=[("selected", WALNUT_BROWN)],
        foreground=[("selected", WHITE)],
    )
    style.configure(
        "Treeview.Heading",
        font=("Segoe UI Semibold", 9),
        background=TABLE_HEAD_BG,
        foreground=ESPRESSO_DARK,
        relief="flat",
    )
    style.map(
        "Treeview.Heading",
        background=[("active", PARCHMENT)],
    )


def make_pill_button(parent, text, bg_color, hover_color, command, width=220, height=40):
    btn_canvas = tk.Canvas(
        parent,
        width=width,
        height=height,
        bg=parent.cget("bg"),
        highlightthickness=0,
        bd=0,
        cursor="hand2",
    )
    r = height // 2

    def draw_pill(fill):
        btn_canvas.delete("pill")
        btn_canvas.create_arc(0, 0, height, height, start=90, extent=180, fill=fill, outline=fill, tags="pill")
        btn_canvas.create_arc(width - height, 0, width, height, start=270, extent=180, fill=fill, outline=fill, tags="pill")
        btn_canvas.create_rectangle(r, 0, width - r, height, fill=fill, outline=fill, tags="pill")
        btn_canvas.create_text(
            width // 2,
            height // 2,
            text=text,
            fill=WHITE,
            font=("Segoe UI Bold", 10),
            tags="pill",
        )

    draw_pill(bg_color)
    btn_canvas.bind("<Enter>", lambda _e: draw_pill(hover_color))
    btn_canvas.bind("<Leave>", lambda _e: draw_pill(bg_color))
    btn_canvas.bind("<Button-1>", lambda _e: command())

    def set_text(new_text):
        nonlocal text
        text = new_text
        draw_pill(bg_color)

    btn_canvas.set_text = set_text
    return btn_canvas


def open_asset_modal(parent, app, edit_asset=None):
    win = tk.Toplevel(parent)
    win.title("Edit Item" if edit_asset else "Add Book / Equipment")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text="Edit Item" if edit_asset else "Add Book / Equipment",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 15)
    ).pack(anchor="w", pady=(0, 10))

    code_e = ttk.Entry(frame, width=38)
    title_e = ttk.Entry(frame, width=38)
    type_cb = ttk.Combobox(frame, values=["Book", "Equipment"], state="readonly", width=36)
    cat_e = ttk.Entry(frame, width=38)
    loc_e = ttk.Entry(frame, width=38)
    qty_e = ttk.Entry(frame, width=38)
    cond_cb = ttk.Combobox(frame, values=["Good", "Fair", "Needs Maintenance"], state="readonly", width=36)

    existing_codes = [a["asset_code"] for a in app.data.get("assets", [])]

    if edit_asset:
        code_e.insert(0, edit_asset["asset_code"])
        code_e.config(state="disabled")
        title_e.insert(0, edit_asset["title"])
        type_cb.set(edit_asset["asset_type"])
        cat_e.insert(0, edit_asset["category"])
        loc_e.insert(0, edit_asset["location"])
        qty_e.insert(0, str(edit_asset["total_qty"]))
        cond_cb.set(edit_asset["condition_status"])
    else:
        type_cb.set("Book")
        code_e.insert(0, _suggest_next_code(existing_codes, "BK", 101, 3))
        cat_e.insert(0, "General")
        loc_e.insert(0, "Shelf A-1")
        qty_e.insert(0, "1")
        cond_cb.set("Good")

        def on_type_change(_=None):
            curr = code_e.get().strip().upper()
            if not curr or curr.startswith("BK-") or curr.startswith("EQ-"):
                prefix = "BK" if type_cb.get() == "Book" else "EQ"
                start_n = 101 if prefix == "BK" else 201
                code_e.delete(0, "end")
                code_e.insert(0, _suggest_next_code(existing_codes, prefix, start_n, 3))

        type_cb.bind("<<ComboboxSelected>>", on_type_change)

    for lbl, w in [
        ("Code:", code_e), ("Title:", title_e), ("Type:", type_cb),
        ("Category:", cat_e), ("Location:", loc_e), ("Total Qty:", qty_e), ("Condition:", cond_cb),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(3, 1))
        w.pack(fill="x", pady=(0, 5))

    def save(_=None):
        try:
            uid = app.current_user["id"]
            if edit_asset:
                db.update_asset(
                    uid, edit_asset["id"], title_e.get(), type_cb.get(),
                    cat_e.get(), loc_e.get(), qty_e.get(), cond_cb.get(),
                )
                msg = f"Updated '{title_e.get().strip()}'."
            else:
                db.add_asset(
                    uid, code_e.get(), title_e.get(), type_cb.get(),
                    cat_e.get(), loc_e.get(), qty_e.get(), cond_cb.get(),
                )
                msg = f"Added '{title_e.get().strip()}' to inventory."
            win.destroy()
            app.refresh_data(flash_msg=msg, flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(10, 0))
    ttk.Button(btns, text="Save", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    title_e.focus_set()


def open_borrower_modal(parent, app, edit_borrower=None):
    win = tk.Toplevel(parent)
    win.title("Edit Borrower" if edit_borrower else "Add Borrower")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text="Edit Borrower" if edit_borrower else "Add Borrower",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 15)
    ).pack(anchor="w", pady=(0, 10))

    code_e = ttk.Entry(frame, width=40)
    name_e = ttk.Entry(frame, width=40)
    grp_e = ttk.Entry(frame, width=40)
    cnt_e = ttk.Entry(frame, width=40)
    email_e = ttk.Entry(frame, width=40)

    if edit_borrower:
        code_e.insert(0, edit_borrower["code_no"])
        name_e.insert(0, edit_borrower["full_name"])
        grp_e.insert(0, edit_borrower["group_dept"])
        cnt_e.insert(0, edit_borrower.get("contact") or "")
        email_e.insert(0, edit_borrower.get("email") or "")
    else:
        existing_codes = [b["code_no"] for b in app.data.get("borrowers", [])]
        code_e.insert(0, _suggest_next_code(existing_codes, "BRW", 1, 2))
        grp_e.insert(0, "Student")

    for lbl, w in [
        ("Code:", code_e),
        ("Full Name:", name_e),
        ("Group / Dept:", grp_e),
        ("Contact Number:", cnt_e),
        ("Email Address:", email_e),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(4, 2))
        w.pack(fill="x", pady=(0, 6))

    def save(_=None):
        try:
            uid = app.current_user["id"]
            if edit_borrower:
                db.update_borrower(
                    uid, edit_borrower["id"], code_e.get(), name_e.get(),
                    grp_e.get(), cnt_e.get(), email_e.get(),
                )
                msg = f"Updated borrower '{name_e.get().strip()}'."
            else:
                db.add_borrower(
                    uid, code_e.get(), name_e.get(),
                    grp_e.get(), cnt_e.get(), email_e.get(),
                )
                msg = f"Added borrower '{name_e.get().strip()}'."
            win.destroy()
            app.refresh_data(flash_msg=msg, flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(10, 0))
    ttk.Button(btns, text="Save", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    name_e.focus_set()


def open_borrow_modal(parent, app, preselect_asset_id=None):
    avail_assets = [a for a in app.data["assets"] if int(a["available_qty"]) > 0]
    if not avail_assets:
        messagebox.showinfo("No Available Items", "Add an item with available stock first.")
        return
    if not app.data["borrowers"]:
        messagebox.showinfo("No Borrowers", "Add a borrower first.")
        return

    win = tk.Toplevel(parent)
    win.title("Borrow Book / Equipment")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(
        frame, text="Borrow Book / Equipment",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 15)
    ).pack(anchor="w", pady=(0, 10))

    asset_map = {f"{a['asset_code']} — {a['title']} (Avail: {a['available_qty']})": a["id"] for a in avail_assets}
    asset_cb = ttk.Combobox(frame, values=list(asset_map.keys()), state="readonly", width=44)
    selected_label = next(iter(asset_map))
    if preselect_asset_id is not None:
        for lbl, aid in asset_map.items():
            if aid == preselect_asset_id:
                selected_label = lbl
                break
    asset_cb.set(selected_label)

    b_map = {f"{b['code_no']} — {b['full_name']} ({b['group_dept']})": b for b in app.data["borrowers"]}
    b_cb = ttk.Combobox(frame, values=list(b_map.keys()), state="readonly", width=44)
    b_cb.set(next(iter(b_map)))

    qty_e = ttk.Entry(frame, width=46)
    qty_e.insert(0, "1")

    b_date_e = ttk.Entry(frame, width=46)
    b_date_e.insert(0, date.today().isoformat())

    due_wrap = tk.Frame(frame, bg=WHITE)
    d_date_e = ttk.Entry(due_wrap, width=24)
    d_date_e.insert(0, (date.today() + timedelta(days=7)).isoformat())
    d_date_e.pack(side="left", fill="x", expand=True)

    def apply_due_offset(days):
        try:
            base = date.fromisoformat(b_date_e.get().strip())
        except ValueError:
            base = date.today()
        d_date_e.delete(0, "end")
        d_date_e.insert(0, (base + timedelta(days=days)).isoformat())

    for d_opt in (3, 7, 14):
        ttk.Button(
            due_wrap,
            text=f"+{d_opt}d",
            style="Small.TButton",
            command=lambda d=d_opt: apply_due_offset(d),
        ).pack(side="left", padx=(4, 0))

    notes_e = ttk.Entry(frame, width=46)
    phone_e = ttk.Entry(frame, width=46)
    email_e = ttk.Entry(frame, width=46)

    def sync_borrower_contact(_=None):
        b = b_map.get(b_cb.get())
        if not b:
            return
        phone_e.delete(0, "end")
        phone_e.insert(0, b.get("contact") or "")
        email_e.delete(0, "end")
        email_e.insert(0, b.get("email") or "")

    b_cb.bind("<<ComboboxSelected>>", sync_borrower_contact)
    sync_borrower_contact()

    for lbl, w in [
        ("Book / Equipment:", asset_cb),
        ("Borrower:", b_cb),
        ("Quantity:", qty_e),
        ("Borrowed Date (YYYY-MM-DD):", b_date_e),
        ("Due Date (YYYY-MM-DD):", due_wrap),
        ("Notes:", notes_e),
        ("Borrower Contact Number:", phone_e),
        ("Borrower Email:", email_e),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(3, 1))
        w.pack(fill="x", pady=(0, 5))

    def save(_=None):
        try:
            borrower_obj = b_map[b_cb.get()]
            db.create_borrow_record(
                app.current_user["id"],
                asset_map[asset_cb.get()],
                borrower_obj["id"],
                qty_e.get(),
                b_date_e.get(),
                d_date_e.get(),
                notes_e.get(),
                phone_e.get(),
                email_e.get(),
            )
            win.destroy()
            app.refresh_data(
                flash_msg=f"Recorded borrow transaction for {borrower_obj['full_name']}.",
                flash_kind="success",
            )
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(10, 0))
    ttk.Button(btns, text="Confirm Borrow", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    asset_cb.focus_set()


def open_edit_record_modal(parent, app, rec):
    win = tk.Toplevel(parent)
    win.title("Update Borrow Record")
    win.configure(bg=WHITE)
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = tk.Frame(win, bg=WHITE, padx=24, pady=20)
    frame.pack(fill="both", expand=True)
    tk.Label(frame, text=f"Update: {rec['asset_title']}", bg=WHITE, fg=INK, font=("Segoe UI Bold", 15)).pack(anchor="w", pady=(0, 6))

    tk.Label(
        frame, text=f"Borrower: {rec['borrower_name']} · Borrowed: {rec['borrowed_date']}",
        bg=WHITE, fg=MUTED, font=("Segoe UI", 9),
    ).pack(anchor="w", pady=(0, 8))

    due_e = ttk.Entry(frame, width=40)
    due_e.insert(0, rec["due_date"])
    notes_e = ttk.Entry(frame, width=40)
    notes_e.insert(0, rec["notes"] or "")
    phone_e = ttk.Entry(frame, width=40)
    phone_e.insert(0, rec.get("borrower_phone") or "")
    email_e = ttk.Entry(frame, width=40)
    email_e.insert(0, rec.get("borrower_email") or "")

    for lbl, w in [
        ("Due Date (YYYY-MM-DD):", due_e),
        ("Notes:", notes_e),
        ("Borrower Contact Number:", phone_e),
        ("Borrower Email:", email_e),
    ]:
        tk.Label(frame, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(4, 2))
        w.pack(fill="x", pady=(0, 6))

    def save(_=None):
        try:
            db.update_borrow_record(
                app.current_user["id"], rec["id"], due_e.get(), notes_e.get(),
                phone_e.get(), email_e.get(),
            )
            win.destroy()
            app.refresh_data(flash_msg=f"Updated record #{rec['id']}.", flash_kind="success")
        except db.TrackerError as err:
            messagebox.showerror("Error", str(err), parent=win)

    btns = tk.Frame(frame, bg=WHITE)
    btns.pack(fill="x", pady=(10, 0))
    ttk.Button(btns, text="Save Changes", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=8)

    win.bind("<Return>", save)
    win.bind("<Escape>", lambda _e: win.destroy())
    due_e.focus_set()


def open_borrower_history_modal(parent, app, borrower):
    win = tk.Toplevel(parent)
    win.title(f"Borrowing History — {borrower['full_name']}")
    win.configure(bg=PAGE_BG)
    win.geometry("880x480")
    win.minsize(720, 380)
    win.transient(parent)
    win.grab_set()

    wrap = tk.Frame(win, bg=PAGE_BG, padx=20, pady=16)
    wrap.pack(fill="both", expand=True)
    wrap.grid_columnconfigure(0, weight=1)
    wrap.grid_rowconfigure(2, weight=1)

    header = tk.Frame(wrap, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=14, pady=12)
    header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    tk.Label(
        header,
        text=f"{borrower['full_name']} ({borrower['code_no']}) — {borrower['group_dept']}",
        bg=WHITE, fg=INK, font=("Segoe UI Bold", 13),
    ).pack(anchor="w")
    tk.Label(
        header,
        text=f"Contact: {_format_contact_pair(borrower.get('contact'), borrower.get('email'))}",
        bg=WHITE, fg=MUTED, font=("Segoe UI", 9),
    ).pack(anchor="w", pady=(2, 0))

    b_records = [r for r in app.data["records"] if r["borrower_id"] == borrower["id"]]
    overdue_cnt = sum(1 for r in b_records if r["display_status"] == "OVERDUE")
    active_cnt = sum(1 for r in b_records if r["status"] == "BORROWED")
    returned_cnt = sum(1 for r in b_records if r["status"] == "RETURNED")

    stats = tk.Frame(wrap, bg=PAGE_BG)
    stats.grid(row=1, column=0, sticky="ew", pady=(0, 10))
    for idx, (lbl, val, col) in enumerate([
        ("TOTAL LOANS", len(b_records), INK),
        ("ACTIVE BORROWED", active_cnt, TERRACOTTA),
        ("OVERDUE", overdue_cnt, ALERT_RED),
        ("RETURNED", returned_cnt, SUCCESS_GREEN),
    ]):
        stats.grid_columnconfigure(idx, weight=1, uniform="hstat")
        card = tk.Frame(stats, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=8)
        card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 5, 0 if idx == 3 else 5))
        tk.Label(card, text=lbl, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).pack(anchor="w")
        tk.Label(card, text=str(val), bg=WHITE, fg=col, font=("Segoe UI Bold", 15)).pack(anchor="w")

    table_box = tk.Frame(wrap, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
    table_box.grid(row=2, column=0, sticky="nsew")
    table_box.grid_columnconfigure(0, weight=1)
    table_box.grid_rowconfigure(0, weight=1)

    cols = ("id", "item", "qty", "borrowed_date", "due_date", "returned_date", "status", "notes")
    tree = ttk.Treeview(table_box, columns=cols, show="headings", selectmode="browse")
    vsb = ttk.Scrollbar(table_box, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")

    specs = [
        ("id", "ID", 45, False, "w"),
        ("item", "Book / Equipment", 210, True, "w"),
        ("qty", "Qty", 50, False, "center"),
        ("borrowed_date", "Borrowed", 95, False, "w"),
        ("due_date", "Due Date", 95, False, "w"),
        ("returned_date", "Returned", 95, False, "w"),
        ("status", "Status", 90, False, "w"),
        ("notes", "Notes", 160, True, "w"),
    ]
    for cid, htext, w, stretch, anc in specs:
        tree.heading(cid, text=htext, anchor=anc)
        tree.column(cid, width=w, minwidth=40, stretch=stretch, anchor=anc)

    tree.tag_configure("odd", background=ZEBRA_ROW)
    tree.tag_configure("even", background=WHITE)
    tree.tag_configure("overdue", background=ALERT_BG, foreground=ALERT_RED)
    tree.tag_configure("returned", foreground=SUCCESS_GREEN)

    for idx, r in enumerate(b_records):
        row_tags = ["odd" if idx % 2 else "even"]
        if r["display_status"] == "OVERDUE":
            row_tags.append("overdue")
        elif r["display_status"] == "RETURNED":
            row_tags.append("returned")
        tree.insert(
            "", "end", tags=tuple(row_tags),
            values=[
                r["id"],
                f"{r['asset_title']} [{r['asset_code']}]",
                r["qty_borrowed"],
                r["borrowed_date"],
                r["due_date"],
                r["returned_date"] or "—",
                r["display_status"],
                r["notes"] or "—",
            ],
        )

    footer = tk.Frame(wrap, bg=PAGE_BG)
    footer.grid(row=3, column=0, sticky="ew", pady=(10, 0))
    ttk.Button(footer, text="Close", style="Primary.TButton", command=win.destroy).pack(side="right")
    win.bind("<Escape>", lambda _e: win.destroy())


class AuthView(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=WHITE)
        self.app = app
        self._lex_anim_id = None
        self._lex_bubble_id = None
        self._lex_x = -60.0
        self._lex_step = 0
        self.grid_columnconfigure(0, weight=62, uniform="auth")
        self.grid_columnconfigure(1, weight=38, uniform="auth")
        self.grid_rowconfigure(0, weight=1)
        self._build_ui()

    def _cleanup_lex(self):
        if self._lex_anim_id is not None:
            try:
                self.after_cancel(self._lex_anim_id)
            except tk.TclError:
                pass
            self._lex_anim_id = None
        if self._lex_bubble_id is not None:
            try:
                self.after_cancel(self._lex_bubble_id)
            except tk.TclError:
                pass
            self._lex_bubble_id = None

    def _build_ui(self):
        left_panel = tk.Frame(self, bg=WHITE)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(1, weight=1)

        tk.Label(
            left_panel,
            text="WELCOME TO BOOKMARKED",
            bg=WHITE,
            fg=TERRACOTTA,
            font=("Segoe UI Bold", 18),
        ).grid(row=0, column=0, pady=(28, 6))

        art_canvas = tk.Canvas(left_panel, bg=WHITE, highlightthickness=0, bd=0)
        art_canvas.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 14))

        def get_lex_ground_y():
            h = max(art_canvas.winfo_height(), 360)
            cy = h * 0.47
            return min(h - 14, cy + 195)

        def draw_library_art(_=None):
            if not art_canvas.winfo_exists():
                return
            w = max(art_canvas.winfo_width(), 420)
            h = max(art_canvas.winfo_height(), 360)
            cx, cy = w * 0.50, h * 0.47
            art_canvas.delete("art")

            # Warm parchment backdrop shapes
            art_canvas.create_oval(cx - 190, cy - 170, cx + 190, cy + 170, fill=PAGE_BG, outline="", tags="art")
            art_canvas.create_oval(cx - 210, cy - 45, cx - 145, cy + 10, fill="#EAE0CE", outline="", tags="art")
            art_canvas.create_oval(cx + 145, cy - 60, cx + 215, cy - 5, fill="#EAE0CE", outline="", tags="art")

            # Warm vintage reading bulb
            art_canvas.create_oval(cx - 24, cy - 175, cx + 24, cy - 127, fill="#E9B84A", outline="#C98A1E", width=2, tags="art")
            art_canvas.create_rectangle(cx - 9, cy - 129, cx + 9, cy - 118, fill=MUTED, outline="", tags="art")
            for ang_x in (-34, 0, 34):
                art_canvas.create_line(cx + ang_x, cy - 188, cx + ang_x * 1.15, cy - 202, fill="#D4962A", width=2, tags="art")

            # Stacked vintage hardcover books (Olive Moss, Walnut Brown, Terracotta)
            books = [
                (-115, 78, 115, 108, OLIVE_MOSS, "#F5EFE4"),
                (-100, 48, 125, 78, WALNUT_BROWN, "#F2E9D8"),
                (-120, 16, 105, 48, TERRACOTTA, "#FAF2E6"),
            ]
            for x1, y1, x2, y2, cover, pages in books:
                art_canvas.create_rectangle(cx + x1, cy + y1, cx + x2, cy + y2, fill=cover, outline="", tags="art")
                art_canvas.create_rectangle(cx + x1 + 8, cy + y1 + 4, cx + x2 - 8, cy + y2 - 6, fill=pages, outline="", tags="art")

            # Espresso wooden bookshelf
            art_canvas.create_rectangle(cx - 165, cy - 95, cx - 85, cy + 16, fill=ESPRESSO_DARK, outline="", tags="art")
            for shelf_y in (-60, -22):
                art_canvas.create_line(cx - 162, cy + shelf_y, cx - 88, cy + shelf_y, fill=PARCHMENT, width=3, tags="art")
            for idx, bcol in enumerate([TERRACOTTA, OLIVE_MOSS, PARCHMENT, WALNUT_BROWN]):
                bx = cx - 154 + idx * 15
                art_canvas.create_rectangle(bx, cy - 88, bx + 11, cy - 62, fill=bcol, outline="", tags="art")
                art_canvas.create_rectangle(bx, cy - 50, bx + 11, cy - 24, fill=bcol, outline="", tags="art")

            # Parchment ledger / cabinet on right
            art_canvas.create_rectangle(cx + 68, cy - 108, cx + 158, cy + 16, fill="#C59B4E", outline="", tags="art")
            art_canvas.create_rectangle(cx + 78, cy - 96, cx + 148, cy + 6, fill=WHITE, outline="", tags="art")
            art_canvas.create_line(cx + 82, cy - 45, cx + 144, cy - 45, fill="#C59B4E", width=3, tags="art")

            # Wooden library ladder
            art_canvas.create_line(cx - 105, cy + 88, cx - 78, cy - 12, fill=TERRACOTTA_HOVER, width=4, tags="art")
            art_canvas.create_line(cx - 86, cy + 88, cx - 59, cy - 12, fill=TERRACOTTA_HOVER, width=4, tags="art")
            for step_i in range(4):
                sy = cy + 66 - step_i * 20
                sx = cx - 100 + step_i * 6
                art_canvas.create_line(sx, sy, sx + 19, sy, fill=TERRACOTTA_HOVER, width=3, tags="art")

            # Seated reader
            art_canvas.create_oval(cx - 22, cy - 26, cx + 2, cy - 2, fill="#E8B98A", outline="", tags="art")
            art_canvas.create_rectangle(cx - 24, cy - 2, cx + 4, cy + 16, fill=OLIVE_DARK, outline="", tags="art")

            # Standing librarian
            art_canvas.create_oval(cx + 52, cy - 78, cx + 74, cy - 56, fill="#E8B98A", outline="", tags="art")
            art_canvas.create_rectangle(cx + 50, cy - 56, cx + 76, cy - 24, fill=TERRACOTTA, outline="", tags="art")
            art_canvas.create_line(cx + 56, cy - 24, cx + 52, cy + 14, fill=ESPRESSO_DARK, width=5, tags="art")
            art_canvas.create_line(cx + 68, cy - 24, cx + 72, cy + 14, fill=ESPRESSO_DARK, width=5, tags="art")

            # Subtle warm parchment runway line for Lex
            ground_y = get_lex_ground_y()
            art_canvas.create_line(
                24, ground_y, w - 24, ground_y,
                fill=LINE, width=2, dash=(4, 4), tags="art",
            )
            art_canvas.tag_raise("lex")
            art_canvas.tag_raise("lex_bubble")

        def show_lex_greeting(_=None):
            if not art_canvas.winfo_exists():
                return
            if self._lex_bubble_id is not None:
                try:
                    self.after_cancel(self._lex_bubble_id)
                except tk.TclError:
                    pass
                self._lex_bubble_id = None

            art_canvas.delete("lex_bubble")
            w = max(art_canvas.winfo_width(), 420)
            ground_y = get_lex_ground_y()
            bx = max(125, min(w - 125, self._lex_x + 28))
            by = ground_y - 76

            art_canvas.create_rectangle(
                bx - 112, by - 16, bx + 112, by + 12,
                fill=ESPRESSO_DARK, outline=PARCHMENT, width=1, tags="lex_bubble",
            )
            art_canvas.create_text(
                bx, by - 2,
                text="Hi! I'm Lex — ready to track your books!",
                fill=WHITE, font=("Segoe UI Semibold", 8), tags="lex_bubble",
            )

            def hide_bubble():
                self._lex_bubble_id = None
                if art_canvas.winfo_exists():
                    art_canvas.delete("lex_bubble")

            self._lex_bubble_id = self.after(2600, hide_bubble)

        def animate_lex():
            self._lex_anim_id = None
            if not art_canvas.winfo_exists():
                return
            w = max(art_canvas.winfo_width(), 420)
            ground_y = get_lex_ground_y()
            scale = 2
            sprite_h = len(LEX_FRAME_A) * scale

            self._lex_x += 3.5
            if self._lex_x > w + 30:
                self._lex_x = -65.0

            self._lex_step = (self._lex_step + 1) % 6
            frame = LEX_FRAME_A if self._lex_step < 3 else LEX_FRAME_B
            _draw_lex_sprite(art_canvas, self._lex_x, ground_y - sprite_h, frame, scale=scale)
            art_canvas.tag_bind("lex", "<Button-1>", show_lex_greeting)
            art_canvas.tag_raise("lex_bubble")

            self._lex_anim_id = self.after(95, animate_lex)

        art_canvas.bind("<Configure>", draw_library_art)
        art_canvas.bind("<Destroy>", lambda _e: self._cleanup_lex())
        self.app.update_idletasks()
        draw_library_art()
        animate_lex()

        right_panel = tk.Frame(self, bg=WALNUT_BROWN, padx=44, pady=36)
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.grid_columnconfigure(0, weight=1)

        is_signup = tk.BooleanVar(value=False)
        show_pw_var = tk.BooleanVar(value=False)

        heading_lbl = tk.Label(
            right_panel, text="Login Page", bg=WALNUT_BROWN, fg=WHITE, font=("Segoe UI Bold", 19)
        )
        heading_lbl.grid(row=0, column=0, pady=(24, 4))

        sub_lbl = tk.Label(
            right_panel, text="Welcome! Login to your account", bg=WALNUT_BROWN,
            fg=PARCHMENT, font=("Segoe UI", 9)
        )
        sub_lbl.grid(row=1, column=0, pady=(0, 34))

        u_wrap = tk.Frame(right_panel, bg=WALNUT_BROWN)
        u_wrap.grid(row=2, column=0, sticky="ew", pady=(0, 22))
        u_wrap.grid_columnconfigure(1, weight=1)

        tk.Label(u_wrap, text="👤", bg=WALNUT_BROWN, fg=PARCHMENT, font=("Segoe UI", 16)).grid(
            row=0, column=0, rowspan=2, padx=(0, 14), pady=(6, 0)
        )
        tk.Label(
            u_wrap, text="Username", bg=WALNUT_BROWN, fg=WHITE, font=("Segoe UI Semibold", 10), anchor="w"
        ).grid(row=0, column=1, sticky="w")

        user_entry = tk.Entry(
            u_wrap, font=("Segoe UI", 10), bg=WALNUT_BROWN, fg=WHITE,
            insertbackground=WHITE, relief="flat", bd=0,
        )
        user_entry.grid(row=1, column=1, sticky="ew", pady=(6, 4))
        user_entry.insert(0, "librarian")
        tk.Frame(u_wrap, bg=PARCHMENT, height=1).grid(row=2, column=1, sticky="ew")

        p_wrap = tk.Frame(right_panel, bg=WALNUT_BROWN)
        p_wrap.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        p_wrap.grid_columnconfigure(1, weight=1)

        tk.Label(p_wrap, text="🔒", bg=WALNUT_BROWN, fg=PARCHMENT, font=("Segoe UI", 15)).grid(
            row=0, column=0, rowspan=2, padx=(0, 14), pady=(6, 0)
        )
        tk.Label(
            p_wrap, text="Password", bg=WALNUT_BROWN, fg=WHITE, font=("Segoe UI Semibold", 10), anchor="w"
        ).grid(row=0, column=1, sticky="w")

        pw_entry = tk.Entry(
            p_wrap, font=("Segoe UI", 10), bg=WALNUT_BROWN, fg=WHITE,
            insertbackground=WHITE, relief="flat", bd=0, show="•",
        )
        pw_entry.grid(row=1, column=1, sticky="ew", pady=(6, 4))
        pw_entry.insert(0, "BorBook123!")

        def toggle_pw_vis():
            pw_entry.config(show="" if show_pw_var.get() else "•")

        tk.Checkbutton(
            p_wrap,
            text="Show",
            variable=show_pw_var,
            command=toggle_pw_vis,
            bg=WALNUT_BROWN,
            fg=PARCHMENT,
            selectcolor=ESPRESSO_DARK,
            activebackground=WALNUT_BROWN,
            activeforeground=WHITE,
            font=("Segoe UI", 8),
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        ).grid(row=1, column=2, padx=(6, 0))

        tk.Frame(p_wrap, bg=PARCHMENT, height=1).grid(row=2, column=1, columnspan=2, sticky="ew")

        demo_lbl = tk.Label(
            right_panel,
            text="Demo Account: librarian / BorBook123!",
            bg=WALNUT_BROWN,
            fg=PARCHMENT,
            font=("Segoe UI", 8, "underline"),
            cursor="hand2",
        )
        demo_lbl.grid(row=4, column=0, sticky="w", padx=(38, 0), pady=(4, 14))
        demo_lbl.bind(
            "<Button-1>",
            lambda _e: messagebox.showinfo(
                "BookMarked Demo Credentials",
                "Username: librarian\nPassword: BorBook123!\n\nOr use SIGN UP to create a new account.",
                parent=self.app,
            ),
        )

        error_lbl = tk.Label(
            right_panel, text="", bg=WALNUT_BROWN, fg="#FFD6C9",
            font=("Segoe UI Semibold", 9), wraplength=280, justify="left",
        )
        error_lbl.grid(row=5, column=0, sticky="w", padx=(38, 0), pady=(0, 8))

        def submit_primary(_=None):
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
                self._cleanup_lex()
                self.app.on_authenticated(user)
            except db.TrackerError as err:
                error_lbl.config(text=str(err))

        def toggle_signup_mode():
            signup_mode = not is_signup.get()
            is_signup.set(signup_mode)
            error_lbl.config(text="")
            if signup_mode:
                heading_lbl.config(text="SignUp Page")
                sub_lbl.config(text="Create New Account Here")
                primary_btn.set_text("CREATE ACCOUNT")
                secondary_btn.set_text("BACK TO LOGIN")
                user_entry.delete(0, "end")
                pw_entry.delete(0, "end")
                user_entry.focus_set()
            else:
                heading_lbl.config(text="Login Page")
                sub_lbl.config(text="Welcome! Login to your account")
                primary_btn.set_text("LOGIN")
                secondary_btn.set_text("SIGN UP")

        btn_area = tk.Frame(right_panel, bg=WALNUT_BROWN)
        btn_area.grid(row=6, column=0, pady=(12, 0))

        primary_btn = make_pill_button(
            btn_area, "LOGIN", TERRACOTTA, TERRACOTTA_HOVER, submit_primary, width=220, height=40
        )
        primary_btn.pack(pady=(0, 14))

        secondary_btn = make_pill_button(
            btn_area, "SIGN UP", OLIVE_MOSS, OLIVE_DARK, toggle_signup_mode, width=220, height=40
        )
        secondary_btn.pack()

        pw_entry.bind("<Return>", submit_primary)
        user_entry.bind("<Return>", submit_primary)
        user_entry.focus_set()

        if not self.app.db_ready and self.app.db_error:
            error_lbl.config(text=f"MySQL not connected yet: {self.app.db_error}")


class DashboardView(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=PAGE_BG)
        self.app = app
        self.active_tab = "records"
        self.search_var = tk.StringVar()
        self.status_filter_var = tk.StringVar(value="All Statuses")
        self.asset_filter_var = tk.StringVar(value="All Items")
        self.borrower_filter_var = tk.StringVar(value="All Borrowers")
        self._search_trace_id = None
        self._sidebar_anim_id = None
        self._status_reset_id = None
        self._sidebar_open = True
        self._selected_asset_id = None
        self._active_export_fn = None

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self.refresh_data()

    def cleanup(self):
        if self._search_trace_id is not None:
            try:
                self.search_var.trace_remove("write", self._search_trace_id)
            except tk.TclError:
                pass
            self._search_trace_id = None
        if self._sidebar_anim_id is not None:
            try:
                self.after_cancel(self._sidebar_anim_id)
            except tk.TclError:
                pass
            self._sidebar_anim_id = None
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

        color_map = {"success": SUCCESS_GREEN, "error": ALERT_RED, "info": TERRACOTTA}
        self.status_var.set(message)
        self.status_lbl.config(fg=color_map.get(kind, MUTED), font=("Segoe UI Semibold", 9))

        def reset():
            self._status_reset_id = None
            if not self.winfo_exists():
                return
            uname = self.app.current_user["username"] if self.app.current_user else "user"
            self.status_var.set(f"Connected to MySQL · Signed in as @{uname}")
            self.status_lbl.config(fg=MUTED, font=("Segoe UI", 9))

        self._status_reset_id = self.after(duration_ms, reset)

    def _build_sidebar(self):
        expanded_width = 205
        collapsed_width = 60

        sidebar = tk.Frame(self, bg=WALNUT_BROWN, width=expanded_width)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(7, weight=1)

        brand_row = tk.Frame(sidebar, bg=WALNUT_BROWN)
        brand_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(20, 4))

        icon_canvas = tk.Canvas(
            brand_row,
            width=36,
            height=36,
            bg=ESPRESSO_DARK,
            highlightbackground=PARCHMENT,
            highlightthickness=1,
            bd=0,
            cursor="hand2",
        )
        icon_canvas.pack(side="left")
        _draw_quill_book_icon(icon_canvas)

        brand_lbl = tk.Label(
            brand_row, text="BookMarked", bg=WALNUT_BROWN, fg=WHITE,
            font=("Segoe UI Bold", 14), anchor="w", cursor="hand2"
        )
        brand_lbl.pack(side="left", padx=(8, 0))

        sub_lbl = tk.Label(
            sidebar, text="Borrow & Return System", bg=WALNUT_BROWN, fg=PARCHMENT,
            font=("Segoe UI", 8), anchor="w"
        )
        sub_lbl.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 14))

        tk.Frame(sidebar, bg=PARCHMENT, height=1).grid(
            row=2, column=0, sticky="ew", padx=12, pady=(0, 10)
        )

        self.nav_buttons = {}
        nav_specs = [
            ("records", "📋", "Borrow & Return"),
            ("assets", "📚", "Books & Equip."),
            ("borrowers", "👥", "Borrowers"),
        ]
        for idx, (key, icon, text) in enumerate(nav_specs, start=3):
            is_active = key == self.active_tab
            btn = tk.Button(
                sidebar,
                text=f"  {icon}  {text}",
                anchor="w",
                padx=12,
                pady=10,
                font=("Segoe UI Semibold", 9),
                relief="flat",
                bd=0,
                cursor="hand2",
                bg=ESPRESSO_DARK if is_active else WALNUT_BROWN,
                fg=WHITE if is_active else PARCHMENT,
                activebackground=WALNUT_DARK,
                activeforeground=WHITE,
                command=lambda k=key: self.switch_tab(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=10, pady=2)
            self.nav_buttons[key] = (btn, icon, text)

        footer = tk.Frame(sidebar, bg=WALNUT_BROWN, padx=12, pady=12)
        footer.grid(row=8, column=0, sticky="ew")
        tk.Frame(footer, bg=PARCHMENT, height=1).pack(fill="x", pady=(0, 8))

        uname = f"@{self.app.current_user['username']}" if self.app.current_user else "@user"
        user_lbl = tk.Label(
            footer, text=uname, bg=WALNUT_BROWN, fg=PARCHMENT, font=("Segoe UI Semibold", 8), anchor="w"
        )
        user_lbl.pack(fill="x", pady=(0, 6))

        logout_btn = tk.Button(
            footer,
            text="Log out",
            bg=TERRACOTTA,
            fg=WHITE,
            activebackground=TERRACOTTA_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Bold", 8),
            pady=6,
            command=self.app.show_auth_screen,
        )
        logout_btn.pack(fill="x")

        def sync_sidebar_labels(open_state):
            if open_state:
                brand_lbl.pack(side="left", padx=(8, 0))
                sub_lbl.grid()
                user_lbl.pack(fill="x", pady=(0, 6))
                logout_btn.config(text="Log out")
                for _k, (btn, icon, text) in self.nav_buttons.items():
                    btn.config(text=f"  {icon}  {text}", anchor="w", padx=12)
            else:
                brand_lbl.pack_forget()
                sub_lbl.grid_remove()
                user_lbl.pack_forget()
                logout_btn.config(text="Exit")
                for _k, (btn, icon, _text) in self.nav_buttons.items():
                    btn.config(text=icon, anchor="center", padx=4)

        def step_sidebar(target_w):
            self._sidebar_anim_id = None
            if not sidebar.winfo_exists():
                return
            curr_w = sidebar.winfo_width()
            if curr_w <= 1:
                curr_w = expanded_width if self._sidebar_open else collapsed_width
            diff = target_w - curr_w
            if abs(diff) <= 18:
                sidebar.config(width=target_w)
                sync_sidebar_labels(target_w >= expanded_width - 10)
                return
            next_w = curr_w + (18 if diff > 0 else -18)
            sidebar.config(width=next_w)
            if not self._sidebar_open and next_w <= 125:
                sync_sidebar_labels(False)
            self._sidebar_anim_id = self.after(12, lambda: step_sidebar(target_w))

        def toggle_sidebar(_=None):
            if self._sidebar_anim_id is not None:
                self.after_cancel(self._sidebar_anim_id)
                self._sidebar_anim_id = None
            self._sidebar_open = not self._sidebar_open
            if self._sidebar_open:
                sync_sidebar_labels(True)
                step_sidebar(expanded_width)
            else:
                step_sidebar(collapsed_width)

        icon_canvas.bind("<Button-1>", toggle_sidebar)
        brand_lbl.bind("<Button-1>", toggle_sidebar)

    def _build_main_area(self):
        main = tk.Frame(self, bg=PAGE_BG)
        main.grid(row=0, column=1, sticky="nsew", padx=24, pady=20)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(2, weight=1)

        top = tk.Frame(main, bg=PAGE_BG)
        top.grid(row=0, column=0, sticky="ew")
        self.page_title = tk.Label(
            top, text="Borrow & Return Tracker", bg=PAGE_BG, fg=INK, font=("Segoe UI Bold", 22)
        )
        self.page_title.pack(side="left")

        self.refresh_top_btn = ttk.Button(top, text="Refresh", command=self.refresh_data)
        self.refresh_top_btn.pack(side="right")

        self.export_top_btn = ttk.Button(top, text="Export CSV", command=self._trigger_export)
        self.export_top_btn.pack(side="right", padx=(0, 8))

        self.borrow_top_btn = ttk.Button(
            top, text="+ Borrow Book", style="Primary.TButton",
            command=self._open_context_borrow,
        )
        self.add_top_btn = ttk.Button(
            top, text="+ Add Item",
            command=lambda: open_asset_modal(self.app, self.app),
        )

        kpi_row = tk.Frame(main, bg=PAGE_BG)
        kpi_row.grid(row=1, column=0, sticky="ew", pady=16)
        self.kpi_vars = {}
        kpis = [
            ("available_units", "AVAILABLE UNITS", TERRACOTTA),
            ("active_borrowed", "ACTIVE BORROWED", ESPRESSO_DARK),
            ("overdue_loans", "OVERDUE ITEMS", ALERT_RED),
            ("borrowers_count", "REGISTERED BORROWERS", OLIVE_DARK),
        ]
        for idx, (key, title, fg_col) in enumerate(kpis):
            kpi_row.grid_columnconfigure(idx, weight=1, uniform="kpi")
            card = tk.Frame(
                kpi_row, bg=WHITE, highlightbackground=LINE, highlightthickness=1
            )
            card.grid(
                row=0, column=idx, sticky="ew",
                padx=(0 if idx == 0 else 6, 0 if idx == 3 else 6),
            )
            tk.Label(
                card, text=title, bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)
            ).pack(anchor="w", padx=14, pady=(10, 2))
            var = tk.StringVar(value="0")
            self.kpi_vars[key] = var
            tk.Label(
                card, textvariable=var, bg=WHITE, fg=fg_col, font=("Segoe UI Bold", 18)
            ).pack(anchor="w", padx=14, pady=(0, 10))

        self.content = tk.Frame(main, bg=PAGE_BG)
        self.content.grid(row=2, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Ready.")
        self.status_lbl = tk.Label(
            main, textvariable=self.status_var, bg=PAGE_BG,
            fg=MUTED, font=("Segoe UI", 9), anchor="w"
        )
        self.status_lbl.grid(row=3, column=0, sticky="ew", pady=(10, 0))

    def _open_context_borrow(self):
        preselect = self._selected_asset_id if self.active_tab == "assets" else None
        open_borrow_modal(self.app, self.app, preselect_asset_id=preselect)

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
            avail_units = sum(int(a["available_qty"]) for a in self.app.data["assets"])
            active_loans = sum(1 for r in self.app.data["records"] if r["status"] == "BORROWED")
            overdue_loans = sum(1 for r in self.app.data["records"] if r["display_status"] == "OVERDUE")

            self.kpi_vars["available_units"].set(str(avail_units))
            self.kpi_vars["active_borrowed"].set(str(active_loans))
            self.kpi_vars["overdue_loans"].set(str(overdue_loans))
            self.kpi_vars["borrowers_count"].set(str(len(self.app.data["borrowers"])))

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
        self._selected_asset_id = None
        if not preserve_filters:
            self.search_var.set("")
            self.status_filter_var.set("All Statuses")
            self.asset_filter_var.set("All Items")
            self.borrower_filter_var.set("All Borrowers")
        self.active_tab = tab_key

        titles = {
            "records": "Borrow & Return Tracker",
            "assets": "Books & Equipment Inventory",
            "borrowers": "Partner Borrowers",
        }
        self.page_title.config(text=titles[tab_key])
        for k, (btn, _icon, _text) in self.nav_buttons.items():
            btn.config(
                bg=ESPRESSO_DARK if k == tab_key else WALNUT_BROWN,
                fg=WHITE if k == tab_key else PARCHMENT,
            )

        self.borrow_top_btn.pack_forget()
        self.add_top_btn.pack_forget()
        if tab_key == "records":
            self.borrow_top_btn.pack(side="right", padx=(0, 8))
        elif tab_key == "assets":
            self.borrow_top_btn.pack(side="right", padx=(0, 8))
            self.add_top_btn.pack(side="right", padx=(0, 8))

        for w in self.content.winfo_children():
            w.destroy()

        if tab_key == "records":
            self._render_records()
        elif tab_key == "assets":
            self._render_assets()
        elif tab_key == "borrowers":
            self._render_borrowers()

    def _make_table(self, parent, cols, headings, col_specs=None, numeric_cols=()):
        container = tk.Frame(parent, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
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
                    try:
                        return (0, float(raw))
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

    def _render_records(self):
        records = self.app.data["records"]
        wrapper = tk.Frame(self.content, bg=PAGE_BG)
        wrapper.grid(row=0, column=0, sticky="nsew")
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(2, weight=1)

        filter_box = tk.Frame(
            wrapper, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10
        )
        filter_box.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        filter_box.grid_columnconfigure(1, weight=1)

        tk.Label(filter_box, text="Search:", bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        search_e = tk.Entry(
            filter_box, textvariable=self.search_var, font=("Segoe UI", 10),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", padx=(0, 8), ipady=4)

        ttk.Button(filter_box, text="Clear", command=lambda: self.search_var.set("")).grid(
            row=0, column=2, padx=(0, 8)
        )

        status_cb = ttk.Combobox(
            filter_box, textvariable=self.status_filter_var,
            values=["All Statuses", "BORROWED", "OVERDUE", "RETURNED"], state="readonly", width=16,
        )
        status_cb.grid(row=0, column=3)

        overdue_list = [r for r in records if r["display_status"] == "OVERDUE"]
        alert_box = tk.Frame(
            wrapper, bg=ALERT_BG if overdue_list else WHITE,
            highlightbackground=ALERT_BORDER if overdue_list else LINE,
            highlightthickness=1, padx=14, pady=10,
        )
        alert_box.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        tk.Label(
            alert_box, text="OVERDUE & RETURN ALERTS",
            bg=ALERT_BG if overdue_list else WHITE,
            fg=ALERT_RED if overdue_list else TERRACOTTA,
            font=("Segoe UI Semibold", 9),
        ).pack(anchor="w")
        if overdue_list:
            for r in overdue_list[:5]:
                c_str = _format_contact_pair(r.get("borrower_phone"), r.get("borrower_email"))
                tk.Label(
                    alert_box,
                    text=f"• {r['asset_title']} ({r['borrower_name']} · {c_str}) — Due {r['due_date']}",
                    bg=ALERT_BG, fg=ALERT_RED, font=("Segoe UI", 9),
                ).pack(anchor="w", pady=1)
        else:
            tk.Label(
                alert_box, text="• No overdue items right now.", bg=WHITE, fg=MUTED, font=("Segoe UI", 9)
            ).pack(anchor="w")

        cols = (
            "id", "item", "borrower", "contact_info", "qty",
            "borrowed_date", "due_date", "returned_date", "status", "notes",
        )
        headings = [
            "ID", "Book / Equipment", "Borrower", "Contact / Email", "Qty",
            "Borrowed", "Due Date", "Returned", "Status", "Notes",
        ]
        col_specs = [
            (42, 36, False, "w"),
            (185, 130, True, "w"),
            (150, 110, True, "w"),
            (175, 120, True, "w"),
            (46, 40, False, "center"),
            (92, 85, False, "w"),
            (92, 85, False, "w"),
            (92, 85, False, "w"),
            (88, 80, False, "w"),
            (140, 95, True, "w"),
        ]
        tree = self._make_table(
            wrapper, cols, headings, col_specs=col_specs, numeric_cols=("id", "qty"),
        )
        tree.tag_configure("overdue", background=ALERT_BG, foreground=ALERT_RED)
        tree.tag_configure("returned", foreground=SUCCESS_GREEN)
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
                for r in records:
                    if st != "All Statuses" and r["display_status"] != st:
                        continue
                    c_pair = _format_contact_pair(r.get("borrower_phone"), r.get("borrower_email"))
                    hay = (
                        f"{r['asset_code']} {r['asset_title']} {r['borrower_name']} "
                        f"{r['group_dept']} {c_pair} {r.get('notes') or ''}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if r["display_status"] == "OVERDUE":
                        row_tags.append("overdue")
                    elif r["display_status"] == "RETURNED":
                        row_tags.append("returned")

                    vals = [
                        r["id"],
                        f"{r['asset_title']} [{r['asset_code']}]",
                        f"{r['borrower_name']} ({r['group_dept']})",
                        c_pair,
                        r["qty_borrowed"],
                        r["borrowed_date"],
                        r["due_date"],
                        r["returned_date"] or "—",
                        r["display_status"],
                        r["notes"] or "—",
                    ]
                    tree.insert("", "end", iid=str(r["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("bookmarked_records", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        status_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        bar = tk.Frame(wrapper, bg=PAGE_BG)
        bar.grid(row=3, column=0, sticky="ew", pady=(8, 0))

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Record", "Select a borrow record first.")
                return None
            return next((x for x in records if str(x["id"]) == sel[0]), None)

        def on_return():
            rec = get_sel()
            if not rec:
                return
            if rec["status"] == "RETURNED":
                messagebox.showinfo("Already Returned", "This record is already RETURNED.")
                return
            if messagebox.askyesno("Confirm Return", f"Mark '{rec['asset_title']}' as returned today?"):
                try:
                    db.return_borrow_record(self.app.current_user["id"], rec["id"], date.today().isoformat())
                    self.refresh_data(
                        flash_msg=f"Marked '{rec['asset_title']}' as returned.",
                        flash_kind="success",
                    )
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        def on_edit():
            rec = get_sel()
            if rec:
                open_edit_record_modal(self.app, self.app, rec)

        def on_del():
            rec = get_sel()
            if rec and messagebox.askyesno("Delete", "Delete selected record?"):
                try:
                    db.delete_borrow_record(self.app.current_user["id"], rec["id"])
                    self.refresh_data(flash_msg="Deleted borrow record.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_edit())
        ttk.Button(bar, text="Delete Selected", style="Danger.TButton", command=on_del).pack(side="right")
        ttk.Button(bar, text="Edit Due / Notes", command=on_edit).pack(side="right", padx=(0, 8))
        ttk.Button(bar, text="Mark Returned", style="Primary.TButton", command=on_return).pack(side="right", padx=(0, 8))

    def _render_assets(self):
        assets = self.app.data["assets"]
        wrapper = tk.Frame(self.content, bg=PAGE_BG)
        wrapper.grid(row=0, column=0, sticky="nsew")
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(2, weight=1)

        search_box = tk.Frame(
            wrapper, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10
        )
        search_box.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        search_box.grid_columnconfigure(1, weight=1)

        tk.Label(search_box, text="Search:", bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        search_e = tk.Entry(
            search_box, textvariable=self.search_var, font=("Segoe UI", 10),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", padx=(0, 8), ipady=4)

        ttk.Button(search_box, text="Clear", command=lambda: self.search_var.set("")).grid(
            row=0, column=2, padx=(0, 8)
        )

        filter_cb = ttk.Combobox(
            search_box,
            textvariable=self.asset_filter_var,
            values=[
                "All Items", "Available Only", "Out of Stock",
                "Needs Maintenance", "Books Only", "Equipment Only",
            ],
            state="readonly",
            width=18,
        )
        filter_cb.grid(row=0, column=3)

        form = tk.Frame(
            wrapper, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10
        )
        form.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        for col, weight in [(1, 1), (3, 3), (5, 1), (7, 1), (9, 2)]:
            form.grid_columnconfigure(col, weight=weight)

        existing_codes = [a["asset_code"] for a in assets]
        code_e = ttk.Entry(form, width=10)
        code_e.insert(0, _suggest_next_code(existing_codes, "BK", 101, 3))

        title_e = ttk.Entry(form, width=18)
        type_cb = ttk.Combobox(form, values=["Book", "Equipment"], state="readonly", width=11)
        type_cb.set("Book")

        def sync_quick_asset_code(_=None):
            curr = code_e.get().strip().upper()
            if not curr or curr.startswith("BK-") or curr.startswith("EQ-"):
                prefix = "BK" if type_cb.get() == "Book" else "EQ"
                start_n = 101 if prefix == "BK" else 201
                code_e.delete(0, "end")
                code_e.insert(0, _suggest_next_code(existing_codes, prefix, start_n, 3))

        type_cb.bind("<<ComboboxSelected>>", sync_quick_asset_code)

        qty_e = ttk.Entry(form, width=6)
        qty_e.insert(0, "1")
        loc_e = ttk.Entry(form, width=12)
        loc_e.insert(0, "Shelf A-1")

        fields = [("Code:", code_e), ("Title:", title_e), ("Type:", type_cb), ("Qty:", qty_e), ("Loc:", loc_e)]
        for idx, (lbl, w) in enumerate(fields):
            tk.Label(form, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI", 9)).grid(
                row=0, column=idx * 2, sticky="w", padx=(0 if idx == 0 else 6, 3)
            )
            w.grid(row=0, column=idx * 2 + 1, sticky="ew", padx=(0, 6))

        def on_add():
            try:
                added_title = title_e.get().strip()
                db.add_asset(
                    self.app.current_user["id"], code_e.get(), title_e.get(),
                    type_cb.get(), "General", loc_e.get(), qty_e.get(), "Good",
                )
                self.refresh_data(flash_msg=f"Added '{added_title}' to inventory.", flash_kind="success")
            except db.TrackerError as err:
                messagebox.showerror("Error", str(err))

        add_btn = tk.Button(
            form,
            text="+ Add Item",
            bg=TERRACOTTA,
            fg=WHITE,
            activebackground=TERRACOTTA_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Semibold", 9),
            padx=14,
            pady=6,
            command=on_add,
        )
        add_btn.grid(row=0, column=10, sticky="e", padx=(8, 0))

        def on_resize(event):
            is_wide = event.width >= 1150
            add_btn.config(
                font=("Segoe UI Semibold", 11 if is_wide else 9),
                padx=24 if is_wide else 14,
                pady=8 if is_wide else 6,
            )

        form.bind("<Configure>", on_resize)

        cols = ("id", "asset_code", "title", "asset_type", "category", "location", "total_qty", "available_qty", "condition_status")
        headings = ["ID", "Code", "Title", "Type", "Category", "Location", "Total", "Available", "Condition"]
        col_specs = [
            (48, 40, False, "w"),
            (85, 75, False, "w"),
            (230, 150, True, "w"),
            (90, 80, False, "w"),
            (110, 85, True, "w"),
            (110, 85, True, "w"),
            (60, 50, False, "center"),
            (75, 65, False, "center"),
            (125, 95, False, "w"),
        ]
        tree = self._make_table(
            wrapper, cols, headings, col_specs=col_specs, numeric_cols=("id", "total_qty", "available_qty"),
        )
        tree.tag_configure("out_of_stock", background=ALERT_BG, foreground=ALERT_RED)
        tree.tag_configure("maintenance", background=WARN_BG, foreground=WARN_AMBER)
        tree.container.grid(row=2, column=0, sticky="nsew")

        def on_tree_select(_=None):
            sel = tree.selection()
            self._selected_asset_id = int(sel[0]) if sel else None

        tree.bind("<<TreeviewSelect>>", on_tree_select)

        visible_rows_cache = []

        def populate(*_):
            if not tree.winfo_exists():
                return
            try:
                visible_rows_cache.clear()
                q = self.search_var.get().strip().lower()
                flt = self.asset_filter_var.get()
                for row in tree.get_children():
                    tree.delete(row)
                idx = 0
                for r in assets:
                    avail_n = int(r["available_qty"])
                    if flt == "Available Only" and avail_n <= 0:
                        continue
                    if flt == "Out of Stock" and avail_n > 0:
                        continue
                    if flt == "Needs Maintenance" and r["condition_status"] != "Needs Maintenance":
                        continue
                    if flt == "Books Only" and r["asset_type"] != "Book":
                        continue
                    if flt == "Equipment Only" and r["asset_type"] != "Equipment":
                        continue
                    hay = (
                        f"{r['asset_code']} {r['title']} {r['asset_type']} "
                        f"{r['category']} {r['location']} {r['condition_status']}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if avail_n <= 0:
                        row_tags.append("out_of_stock")
                    elif r["condition_status"] == "Needs Maintenance":
                        row_tags.append("maintenance")

                    vals = [r[c] for c in cols]
                    tree.insert("", "end", iid=str(r["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("bookmarked_inventory", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        filter_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        bar = tk.Frame(wrapper, bg=PAGE_BG)
        bar.grid(row=3, column=0, sticky="ew", pady=(8, 0))

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Item", "Select a book or equipment item first.")
                return None
            return next((x for x in assets if str(x["id"]) == sel[0]), None)

        def on_edit():
            item = get_sel()
            if item:
                open_asset_modal(self.app, self.app, edit_asset=item)

        def on_del():
            item = get_sel()
            if item and messagebox.askyesno("Delete", f"Delete '{item['title']}'?"):
                try:
                    db.delete_asset(self.app.current_user["id"], item["id"])
                    self.refresh_data(flash_msg=f"Deleted '{item['title']}'.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_edit())
        ttk.Button(bar, text="Delete Selected", style="Danger.TButton", command=on_del).pack(side="right")
        ttk.Button(bar, text="Edit Selected", command=on_edit).pack(side="right", padx=(0, 8))

    def _render_borrowers(self):
        borrowers = self.app.data["borrowers"]
        wrapper = tk.Frame(self.content, bg=PAGE_BG)
        wrapper.grid(row=0, column=0, sticky="nsew")
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(2, weight=1)

        search_box = tk.Frame(
            wrapper, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10
        )
        search_box.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        search_box.grid_columnconfigure(1, weight=1)

        tk.Label(search_box, text="Search:", bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        search_e = tk.Entry(
            search_box, textvariable=self.search_var, font=("Segoe UI", 10),
            bg=INPUT_BG, fg=INK, insertbackground=INK, relief="solid", bd=1,
        )
        search_e.grid(row=0, column=1, sticky="ew", padx=(0, 8), ipady=4)

        ttk.Button(search_box, text="Clear", command=lambda: self.search_var.set("")).grid(
            row=0, column=2, padx=(0, 8)
        )

        filter_cb = ttk.Combobox(
            search_box,
            textvariable=self.borrower_filter_var,
            values=["All Borrowers", "With Active Loans", "No Active Loans"],
            state="readonly",
            width=18,
        )
        filter_cb.grid(row=0, column=3)

        form = tk.Frame(
            wrapper, bg=WHITE, highlightbackground=LINE, highlightthickness=1, padx=12, pady=10
        )
        form.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        for col, weight in [(1, 1), (3, 2), (5, 2), (7, 2), (9, 2)]:
            form.grid_columnconfigure(col, weight=weight)

        existing_codes = [b["code_no"] for b in borrowers]
        code_e = ttk.Entry(form, width=10)
        code_e.insert(0, _suggest_next_code(existing_codes, "BRW", 1, 2))
        name_e = ttk.Entry(form, width=16)
        grp_e = ttk.Entry(form, width=13)
        grp_e.insert(0, "Student")
        cnt_e = ttk.Entry(form, width=13)
        email_e = ttk.Entry(form, width=16)

        fields = [
            ("Code:", code_e),
            ("Name:", name_e),
            ("Group:", grp_e),
            ("Phone:", cnt_e),
            ("Email:", email_e),
        ]
        for idx, (lbl, w) in enumerate(fields):
            tk.Label(form, text=lbl, bg=WHITE, fg=INK, font=("Segoe UI", 9)).grid(
                row=0, column=idx * 2, sticky="w", padx=(0 if idx == 0 else 6, 3)
            )
            w.grid(row=0, column=idx * 2 + 1, sticky="ew", padx=(0, 6))

        def on_add():
            try:
                added_name = name_e.get().strip()
                db.add_borrower(
                    self.app.current_user["id"], code_e.get(), name_e.get(),
                    grp_e.get(), cnt_e.get(), email_e.get(),
                )
                self.refresh_data(flash_msg=f"Added borrower '{added_name}'.", flash_kind="success")
            except db.TrackerError as err:
                messagebox.showerror("Error", str(err))

        add_btn = tk.Button(
            form,
            text="+ Add Borrower",
            bg=TERRACOTTA,
            fg=WHITE,
            activebackground=TERRACOTTA_HOVER,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI Semibold", 9),
            padx=14,
            pady=6,
            command=on_add,
        )
        add_btn.grid(row=0, column=10, sticky="e", padx=(8, 0))

        def on_resize(event):
            is_wide = event.width >= 1150
            add_btn.config(
                font=("Segoe UI Semibold", 11 if is_wide else 9),
                padx=24 if is_wide else 14,
                pady=8 if is_wide else 6,
            )

        form.bind("<Configure>", on_resize)

        cols = ("id", "code_no", "full_name", "group_dept", "contact", "email", "active_loans", "total_loans")
        headings = ["ID", "Code", "Borrower Name", "Group / Dept", "Contact No.", "Email", "Active Loans", "Total Loans"]
        col_specs = [
            (45, 38, False, "w"),
            (82, 70, False, "w"),
            (175, 130, True, "w"),
            (145, 110, True, "w"),
            (120, 100, False, "w"),
            (175, 125, True, "w"),
            (90, 75, False, "center"),
            (90, 75, False, "center"),
        ]
        tree = self._make_table(
            wrapper, cols, headings, col_specs=col_specs, numeric_cols=("id", "active_loans", "total_loans"),
        )
        tree.tag_configure("has_active", foreground=TERRACOTTA_HOVER)
        tree.container.grid(row=2, column=0, sticky="nsew")

        visible_rows_cache = []

        def populate(*_):
            if not tree.winfo_exists():
                return
            try:
                visible_rows_cache.clear()
                q = self.search_var.get().strip().lower()
                flt = self.borrower_filter_var.get()
                for row in tree.get_children():
                    tree.delete(row)
                idx = 0
                for r in borrowers:
                    active_cnt = int(r["active_loans"] or 0)
                    if flt == "With Active Loans" and active_cnt <= 0:
                        continue
                    if flt == "No Active Loans" and active_cnt > 0:
                        continue
                    hay = (
                        f"{r['code_no']} {r['full_name']} {r['group_dept']} "
                        f"{r.get('contact') or ''} {r.get('email') or ''}"
                    ).lower()
                    if q and q not in hay:
                        continue

                    row_tags = ["odd" if idx % 2 else "even"]
                    if active_cnt > 0:
                        row_tags.append("has_active")

                    vals = [
                        r["id"],
                        r["code_no"],
                        r["full_name"],
                        r["group_dept"],
                        r.get("contact") or "—",
                        r.get("email") or "—",
                        r["active_loans"],
                        r["total_loans"],
                    ]
                    tree.insert("", "end", iid=str(r["id"]), tags=tuple(row_tags), values=vals)
                    visible_rows_cache.append(vals)
                    idx += 1
            except tk.TclError:
                pass

        self._active_export_fn = lambda: self._export_rows_to_csv("bookmarked_borrowers", headings, visible_rows_cache)
        self._search_trace_id = self.search_var.trace_add("write", populate)
        filter_cb.bind("<<ComboboxSelected>>", populate)
        populate()

        bar = tk.Frame(wrapper, bg=PAGE_BG)
        bar.grid(row=3, column=0, sticky="ew", pady=(8, 0))

        def get_sel():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select Borrower", "Select a borrower first.")
                return None
            return next((x for x in borrowers if str(x["id"]) == sel[0]), None)

        def on_history():
            b = get_sel()
            if b:
                open_borrower_history_modal(self.app, self.app, b)

        def on_edit():
            b = get_sel()
            if b:
                open_borrower_modal(self.app, self.app, edit_borrower=b)

        def on_del():
            b = get_sel()
            if b and messagebox.askyesno("Delete", f"Delete borrower '{b['full_name']}'?"):
                try:
                    db.delete_borrower(self.app.current_user["id"], b["id"])
                    self.refresh_data(flash_msg=f"Deleted borrower '{b['full_name']}'.", flash_kind="info")
                except db.TrackerError as err:
                    messagebox.showerror("Error", str(err))

        tree.bind("<Double-1>", lambda _e: on_history())
        ttk.Button(bar, text="Delete Selected", style="Danger.TButton", command=on_del).pack(side="right")
        ttk.Button(bar, text="Edit Selected", command=on_edit).pack(side="right", padx=(0, 8))
        ttk.Button(bar, text="View History", style="Primary.TButton", command=on_history).pack(side="right", padx=(0, 8))