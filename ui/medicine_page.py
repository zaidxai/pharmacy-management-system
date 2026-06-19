# ui/medicine_page.py
import customtkinter as ctk
from tkinter import ttk, messagebox
from backend.medicine_manager import MedicineManager
from tkcalendar import DateEntry
from datetime import datetime
from ui.theme import *


class MedicinePage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller   = controller
        self.manager      = MedicineManager()
        self._editing_id  = None
        self._all_meds    = []
        self._build()
        self.load_medicines()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        page_header(self, "💊  Medicine Management",
                    subtitle="Add, edit and search pharmacy medicines")

        # Body: left form | right table
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=5)
        body.grid_rowconfigure(0, weight=1)

        # ── LEFT FORM ─────────────────────────────────────────────────────────
        form_card = card(body)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        section_label(form_card, "➕  Add / Edit Medicine")
        self._build_form(form_card)

        # ── RIGHT TABLE ───────────────────────────────────────────────────────
        tbl_card = card(body)
        tbl_card.grid(row=0, column=1, sticky="nsew")
        self._build_search_bar(tbl_card)
        self._build_table(tbl_card)
        self._build_table_footer(tbl_card)

    # ── Form ──────────────────────────────────────────────────────────────────
    def _build_form(self, parent):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        def row(lbl_text, widget):
            r = ctk.CTkFrame(f, fg_color="transparent")
            r.pack(fill="x", pady=6)
            field_label(r, lbl_text).pack(anchor="w", pady=(0, 3))
            widget(r).pack(fill="x")

        def make_entry(ph):
            return lambda r: field_entry(r, placeholder=ph, width=0)

        row("Medicine Name", make_entry("e.g. Paracetamol 500mg"))
        self.name_entry = f.winfo_children()[-1].winfo_children()[-1]
        self.name_entry.bind("<KeyRelease>", self._cap_name)

        row("Batch Number", make_entry("e.g. BT-20240101"))
        self.batch_entry = f.winfo_children()[-1].winfo_children()[-1]

        row("Quantity", make_entry("e.g. 100"))
        self.qty_entry = f.winfo_children()[-1].winfo_children()[-1]

        row("Price (Rs.)", make_entry("e.g. 25.50"))
        self.price_entry = f.winfo_children()[-1].winfo_children()[-1]

        # Expiry date
        exp_r = ctk.CTkFrame(f, fg_color="transparent")
        exp_r.pack(fill="x", pady=6)
        field_label(exp_r, "Expiry Date").pack(anchor="w", pady=(0, 3))
        self.expiry_entry = DateEntry(exp_r, width=18,
                                      background=C_PRIMARY, foreground="white",
                                      borderwidth=0, date_pattern="yyyy-mm-dd",
                                      font=(FONT, 10))
        self.expiry_entry.pack(anchor="w")

        # Divider
        ctk.CTkFrame(f, height=1, fg_color=C_BORDER).pack(fill="x", pady=14)

        # Buttons
        btn_row = ctk.CTkFrame(f, fg_color="transparent")
        btn_row.pack(fill="x")

        self.submit_btn = primary_button(btn_row, "Add Medicine", icon="➕",
                                         command=self._submit, width=0)
        self.submit_btn.pack(fill="x", pady=(0, 6))

        self.cancel_btn = danger_button(btn_row, "❌  Cancel Edit",
                                        command=self._cancel, width=0)
        self.cancel_btn.pack(fill="x", pady=(0, 6))
        self.cancel_btn.pack_forget()

        secondary_button(btn_row, "Clear Fields", icon="🔄",
                         command=self._clear, width=0).pack(fill="x")

    # ── Search bar ────────────────────────────────────────────────────────────
    def _build_search_bar(self, parent):
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(10, 4))

        # Search entry
        self.search_entry = field_entry(bar, placeholder="🔍  Search medicines…",
                                        width=220)
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", lambda e: self._apply_filters())

        # Search-by dropdown
        self.search_type = ctk.CTkComboBox(bar,
                                           values=["Name", "Batch", "All Fields"],
                                           width=110, height=36,
                                           fg_color=C_BG, border_color=C_BORDER,
                                           button_color=C_BORDER,
                                           dropdown_fg_color=C_SURFACE,
                                           font=BODY())
        self.search_type.set("Name")
        self.search_type.pack(side="left", padx=(0, 10))

        # Filter dropdowns
        self.stock_filter = ctk.CTkComboBox(
            bar, values=["All", "Low Stock (<10)", "Out of Stock", "In Stock"],
            width=140, height=36, fg_color=C_BG, border_color=C_BORDER,
            button_color=C_BORDER, dropdown_fg_color=C_SURFACE, font=BODY())
        self.stock_filter.set("All")
        self.stock_filter.pack(side="left", padx=(0, 10))
        self.stock_filter.bind("<<ComboboxSelected>>",
                               lambda e: self._apply_filters())

        self.expiry_filter = ctk.CTkComboBox(
            bar, values=["All", "Expiring Soon (30d)", "Expired", "Valid"],
            width=160, height=36, fg_color=C_BG, border_color=C_BORDER,
            button_color=C_BORDER, dropdown_fg_color=C_SURFACE, font=BODY())
        self.expiry_filter.set("All")
        self.expiry_filter.pack(side="left", padx=(0, 10))
        self.expiry_filter.bind("<<ComboboxSelected>>",
                                lambda e: self._apply_filters())

        secondary_button(bar, "Clear", icon="✕",
                         command=self._clear_search,
                         width=80).pack(side="left")

    # ── Table ─────────────────────────────────────────────────────────────────
    def _build_table(self, parent):
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=16, pady=(4, 0))

        sname = apply_table_style("Med.Treeview")
        cols  = ("ID", "Name", "Batch", "Qty", "Price", "Expiry", "Status")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                 height=18, style=sname)

        widths = {"ID":44,"Name":180,"Batch":110,"Qty":60,
                  "Price":90,"Expiry":100,"Status":110}
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths[c], anchor="center")

        self.tree.tag_configure("odd",     background="#f8fafc")
        self.tree.tag_configure("even",    background="#ffffff")
        self.tree.tag_configure("low",     background="#fef9c3")
        self.tree.tag_configure("out",     background="#fee2e2")
        self.tree.tag_configure("expiring",background="#fff7ed")

        ys = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        xs = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        tf.grid_rowconfigure(0, weight=1)
        tf.grid_columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", self._on_double)

    # ── Table footer ─────────────────────────────────────────────────────────
    def _build_table_footer(self, parent):
        foot = ctk.CTkFrame(parent, fg_color="transparent")
        foot.pack(fill="x", padx=16, pady=8)

        self.stats_lbl = ctk.CTkLabel(foot, text="", font=SMALL(),
                                      text_color=C_TEXT_MUTED)
        self.stats_lbl.pack(side="left")

        secondary_button(foot, "Export CSV", icon="📤",
                         command=self._export, width=110).pack(side="right", padx=(6, 0))
        primary_button(foot, "Refresh", icon="⟳",
                       command=self.load_medicines, width=100).pack(side="right")

    # ── Data ──────────────────────────────────────────────────────────────────
    def load_medicines(self):
        self._all_meds = self.manager.get_all_medicines()
        self._render(self._all_meds)

    def _render(self, meds):
        for r in self.tree.get_children():
            self.tree.delete(r)

        for i, m in enumerate(meds):
            qty = int(m.quantity)
            if qty == 0:
                status = "❌ Out of Stock"; tag = "out"
            elif qty < 10:
                status = "⚠️ Low Stock";    tag = "low"
            else:
                status = "✅ In Stock";     tag = ("odd" if i%2 else "even")

            # Check expiry
            try:
                exp = datetime.strptime(m.expiry, "%Y-%m-%d")
                if (exp - datetime.now()).days < 30:
                    tag = "expiring"
            except Exception:
                pass

            self.tree.insert("", "end", iid=str(m.id), tags=(tag,),
                             values=(m.id, m.name, m.batch, m.quantity,
                                     f"Rs.{float(m.price):.2f}", m.expiry, status))

        total = len(self._all_meds)
        low   = sum(1 for m in self._all_meds if 0 < int(m.quantity) < 10)
        out   = sum(1 for m in self._all_meds if int(m.quantity) == 0)
        self.stats_lbl.configure(
            text=f"{total} medicines  •  ⚠️ Low: {low}  •  ❌ Out: {out}"
        )

    def _apply_filters(self, event=None):
        q      = self.search_entry.get().strip().lower()
        stype  = self.search_type.get()
        sfilt  = self.stock_filter.get()
        efilt  = self.expiry_filter.get()
        data   = self._all_meds.copy()

        if q:
            if stype == "Name":
                data = [m for m in data if q in m.name.lower()]
            elif stype == "Batch":
                data = [m for m in data if q in m.batch.lower()]
            else:
                data = [m for m in data if any(q in str(x).lower()
                        for x in (m.name, m.batch, m.quantity, m.price, m.expiry))]

        if sfilt == "Low Stock (<10)":
            data = [m for m in data if 0 < int(m.quantity) < 10]
        elif sfilt == "Out of Stock":
            data = [m for m in data if int(m.quantity) == 0]
        elif sfilt == "In Stock":
            data = [m for m in data if int(m.quantity) > 0]

        if efilt == "Expiring Soon (30d)":
            data = [m for m in data if self._is_expiring(m.expiry)]
        elif efilt == "Expired":
            data = [m for m in data if self._is_expired(m.expiry)]
        elif efilt == "Valid":
            data = [m for m in data if not self._is_expired(m.expiry)]

        self._render(data)

    @staticmethod
    def _is_expiring(s, days=30):
        try:
            d = (datetime.strptime(s, "%Y-%m-%d") - datetime.now()).days
            return 0 <= d <= days
        except Exception: return False

    @staticmethod
    def _is_expired(s):
        try: return datetime.strptime(s, "%Y-%m-%d") < datetime.now()
        except Exception: return False

    # ── Form interactions ─────────────────────────────────────────────────────
    def _cap_name(self, event=None):
        txt = self.name_entry.get()
        pos = self.name_entry.index("insert")
        new = " ".join(w.capitalize() for w in txt.split(" "))
        if txt != new:
            self.name_entry.delete(0, "end")
            self.name_entry.insert(0, new)
            self.name_entry.icursor(pos)

    def _clear(self):
        for e in (self.name_entry, self.batch_entry,
                  self.qty_entry, self.price_entry):
            e.delete(0, "end")
        self.expiry_entry.set_date(datetime.now())

    def _clear_search(self):
        self.search_entry.delete(0, "end")
        self.search_type.set("Name")
        self.stock_filter.set("All")
        self.expiry_filter.set("All")
        self._render(self._all_meds)

    def _on_double(self, event):
        sel = self.tree.selection()
        if not sel: return
        vals = self.tree.item(sel[0], "values")
        self._editing_id = vals[0]

        for e, v in zip((self.name_entry, self.batch_entry,
                         self.qty_entry, self.price_entry),
                        (vals[1], vals[2],
                         ''.join(filter(str.isdigit, str(vals[3]))),
                         str(vals[4]).replace("Rs.", "").replace(",", "").strip())):
            e.delete(0, "end")
            e.insert(0, v)
        try:
            self.expiry_entry.set_date(datetime.strptime(vals[5], "%Y-%m-%d"))
        except Exception: pass

        self.submit_btn.configure(text="✏️  Update Medicine",
                                  fg_color=C_AMBER, hover_color="#b45309")
        self.cancel_btn.pack(fill="x", pady=(0, 6))

    def _cancel(self):
        self._editing_id = None
        self._clear()
        self.submit_btn.configure(text="➕  Add Medicine",
                                  fg_color=C_PRIMARY, hover_color=C_PRIMARY_DARK)
        self.cancel_btn.pack_forget()

    def _submit(self):
        name   = self.name_entry.get().strip()
        batch  = self.batch_entry.get().strip()
        qty    = self.qty_entry.get().strip()
        price  = self.price_entry.get().strip()
        expiry = self.expiry_entry.get_date()
        today  = datetime.now().date()

        # ── Validation ────────────────────────────────────────────────────────
        if not all([name, batch, qty, price]):
            messagebox.showerror("Validation", "Please fill all fields."); return
        if len(name) > 30:
            messagebox.showerror("Validation", "Name max 30 characters."); return
        if len(batch) > 30:
            messagebox.showerror("Validation", "Batch max 30 characters."); return
        if name.isdigit():
            messagebox.showerror("Validation", "Name cannot be digits only."); return
        if batch.isalpha():
            messagebox.showerror("Validation", "Batch cannot be letters only."); return
        if not qty.isdigit():
            messagebox.showerror("Validation", "Quantity must be a whole number."); return
        if not price.replace(".", "", 1).isdigit():
            messagebox.showerror("Validation", "Price must be numeric."); return

        qty_i = int(qty); price_f = float(price)
        if qty_i <= 0 or qty_i > 99999:
            messagebox.showerror("Validation", "Quantity must be 1–99999."); return
        if price_f <= 0 or price_f > 999999:
            messagebox.showerror("Validation", "Invalid price."); return
        if expiry < today:
            messagebox.showerror("Validation", "Expiry cannot be in the past."); return

        all_m = self.manager.get_all_medicines()

        if self._editing_id:
            for m in all_m:
                if m.id != int(self._editing_id) and m.batch == batch and m.name == name:
                    messagebox.showerror("Duplicate", f"Batch '{batch}' already exists for '{name}'.")
                    return
            try:
                from backend.database import Database
                db = Database()
                conn = db._connect()
                conn.cursor().execute(
                    "UPDATE medicines SET name=?,batch=?,quantity=?,price=?,expiry=? WHERE id=?",
                    (name, batch, qty, price, str(expiry), self._editing_id))
                conn.commit(); conn.close()
                messagebox.showinfo("Updated", f"'{name}' updated successfully.")
                self._cancel()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        else:
            for m in all_m:
                if m.batch == batch and m.name == name:
                    messagebox.showerror("Duplicate", f"Batch '{batch}' already exists for '{name}'.")
                    return
            self.manager.add_medicine(name, batch, qty, price, str(expiry))
            messagebox.showinfo("Added", f"'{name}' added successfully.")

        self.load_medicines()
        self._clear()

    def _export(self):
        try:
            from tkinter import filedialog
            import csv
            fn = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV","*.csv")])
            if not fn: return
            with open(fn, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Pharmacy Inventory", datetime.now()])
                w.writerow(["ID","Name","Batch","Qty","Price","Expiry","Status"])
                for iid in self.tree.get_children():
                    w.writerow(self.tree.item(iid)["values"])
            messagebox.showinfo("Exported", f"Saved to {fn}")
        except Exception as e:
            messagebox.showerror("Export Failed", str(e))

    def refresh(self):
        self.load_medicines()