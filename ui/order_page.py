# ui/order_page.py
import customtkinter as ctk
from tkinter import ttk, messagebox
from backend.medicine_manager import MedicineManager
from backend.sale_manager import SaleManager
import datetime
from ui.theme import *

class OrderPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller       = controller
        self.medicine_manager = MedicineManager()
        self.sale_manager     = SaleManager()
        self.cart_items       = []
        self._build()
        self.load_medicines()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        page_header(self, "🛒  Process Customer Order",
                    subtitle="Search medicines, build cart and complete sale")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.grid_columnconfigure(0, weight=5)
        body.grid_columnconfigure(1, weight=4)
        body.grid_rowconfigure(0, weight=1)

        # ── LEFT: medicine search ─────────────────────────────────────────────
        left = card(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        section_label(left, "🔍  Search & Select Medicines")
        self._build_med_search(left)

        # ── RIGHT: order panel ────────────────────────────────────────────────
        right = card(body)
        right.grid(row=0, column=1, sticky="nsew")
        section_label(right, "📝  Order Details")
        self._build_order_panel(right)

    # ── Medicine search panel ─────────────────────────────────────────────────
    def _build_med_search(self, parent):
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(0, 8))

        self.search_var = ctk.StringVar()
        se = field_entry(top, placeholder="🔍  Search by name…", width=0)
        se.pack(side="left", fill="x", expand=True, padx=(0, 8))
        se.configure(textvariable=self.search_var)
        se.bind("<KeyRelease>", self._search)
        self.search_entry = se

        primary_button(top, "Refresh", icon="⟳",
                       command=self.load_medicines, width=90).pack(side="left")

        # Table
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        sname = apply_table_style("Ord.Treeview")
        cols  = ("ID", "Name", "Batch", "Stock", "Price", "Expiry")
        self.med_tree = ttk.Treeview(tf, columns=cols, show="headings",
                                     height=14, style=sname)
        widths = {"ID":44,"Name":160,"Batch":90,"Stock":60,"Price":80,"Expiry":90}
        for c in cols:
            self.med_tree.heading(c, text=c)
            self.med_tree.column(c, width=widths[c], anchor="center")
        self.med_tree.tag_configure("out",  foreground="#9ca3af")
        self.med_tree.tag_configure("low",  background="#fef9c3")

        ys = ttk.Scrollbar(tf, orient="vertical", command=self.med_tree.yview)
        self.med_tree.configure(yscrollcommand=ys.set)
        self.med_tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        tf.grid_rowconfigure(0, weight=1)
        tf.grid_columnconfigure(0, weight=1)
        self.med_tree.bind("<<TreeviewSelect>>", self._on_med_select)

    # ── Order panel ───────────────────────────────────────────────────────────
    def _build_order_panel(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # Customer info
        ci = ctk.CTkFrame(scroll, fg_color=C_BG, corner_radius=8,
                          border_width=1, border_color=C_BORDER)
        ci.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(ci, text="Customer Information",
                     font=H3(), text_color=C_TEXT).pack(
            anchor="w", padx=12, pady=(10, 6))

        def lbl_entry(parent, label, ph, attr):
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(fill="x", padx=12, pady=4)
            field_label(r, label).pack(anchor="w", pady=(0, 2))
            e = field_entry(r, placeholder=ph, width=0)
            e.pack(fill="x")
            setattr(self, attr, e)

        lbl_entry(ci, "Customer Name", "Walk-in Customer", "name_entry")
        lbl_entry(ci, "Phone (optional)", "+92 300 0000000", "phone_entry")

        ctk.CTkFrame(ci, height=1, fg_color=C_BORDER).pack(fill="x",
                                                             padx=12, pady=(8, 12))

        # Qty selector
        qty_row = ctk.CTkFrame(scroll, fg_color="transparent")
        qty_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(qty_row, text="Quantity:", font=BODY_BOLD(),
                     text_color=C_TEXT).pack(side="left")
        self.qty_var = ctk.StringVar(value="1")
        self.qty_spin = ctk.CTkEntry(qty_row, textvariable=self.qty_var,
                                     width=60, height=36, fg_color=C_BG,
                                     border_color=C_BORDER, font=BODY_BOLD())
        self.qty_spin.pack(side="left", padx=8)

        primary_button(qty_row, "Add to Cart", icon="➕",
                       command=self._add_to_cart, width=130).pack(side="left", padx=(0, 6))
        danger_button(qty_row, "Remove",
                      command=self._remove_from_cart, width=90).pack(side="left")

        # Cart table
        ctk.CTkLabel(scroll, text="Cart Items",
                     font=H3(), text_color=C_TEXT).pack(anchor="w", pady=(8, 4))

        tf = ctk.CTkFrame(scroll, fg_color="transparent", height=180)
        tf.pack(fill="x", pady=(0, 8))
        tf.pack_propagate(False)

        sname = apply_table_style("Cart.Treeview")
        ccols = ("Medicine","Batch","Qty","Price","Total")
        self.cart_tree = ttk.Treeview(tf, columns=ccols, show="headings",
                                      height=6, style=sname)
        for c in ccols:
            self.cart_tree.heading(c, text=c)
            self.cart_tree.column(c, width=80, anchor="center")

        cys = ttk.Scrollbar(tf, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cys.set)
        self.cart_tree.pack(side="left", fill="both", expand=True)
        cys.pack(side="right", fill="y")

        # Discount row
        disc = ctk.CTkFrame(scroll, fg_color=C_BG, corner_radius=8,
                            border_width=1, border_color=C_BORDER)
        disc.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(disc, text="Discount", font=H3(),
                     text_color=C_TEXT).pack(anchor="w", padx=12, pady=(10, 6))

        dr = ctk.CTkFrame(disc, fg_color="transparent")
        dr.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(dr, text="% ", font=BODY(), text_color=C_TEXT_SECONDARY).pack(side="left")
        self.disc_pct = ctk.StringVar(value="")
        ctk.CTkEntry(dr, textvariable=self.disc_pct, width=60, height=34,
                     fg_color=C_BG, border_color=C_BORDER, font=BODY()).pack(side="left", padx=(0, 16))
        ctk.CTkLabel(dr, text="Rs.", font=BODY(), text_color=C_TEXT_SECONDARY).pack(side="left")
        self.disc_amt = ctk.StringVar(value="")
        ctk.CTkEntry(dr, textvariable=self.disc_amt, width=80, height=34,
                     fg_color=C_BG, border_color=C_BORDER, font=BODY()).pack(side="left")
        self.disc_pct.trace("w", self._pct_changed)
        self.disc_amt.trace("w", self._amt_changed)
        self._disc_lock = False

        # Totals
        tot = ctk.CTkFrame(scroll, fg_color=C_PRIMARY_LIGHT, corner_radius=8)
        tot.pack(fill="x", pady=(0, 10))

        def tot_row(lbl, attr, bold=False):
            r = ctk.CTkFrame(tot, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(r, text=lbl, font=BODY_BOLD() if bold else BODY(),
                         text_color=C_TEXT_SECONDARY).pack(side="left")
            v = ctk.CTkLabel(r, text="Rs.0.00",
                             font=ctk.CTkFont(family=FONT,
                                              size=18 if bold else 11,
                                              weight="bold"),
                             text_color=C_PRIMARY if bold else C_TEXT)
            v.pack(side="right")
            setattr(self, attr, v)

        ctk.CTkFrame(tot, fg_color="transparent", height=6).pack()
        tot_row("Subtotal", "lbl_sub")
        tot_row("Discount", "lbl_disc")
        ctk.CTkFrame(tot, height=1, fg_color=C_BORDER).pack(fill="x", padx=14, pady=2)
        tot_row("TOTAL DUE", "lbl_total", bold=True)
        ctk.CTkFrame(tot, fg_color="transparent", height=6).pack()

        # Payment + actions
        pay_row = ctk.CTkFrame(scroll, fg_color="transparent")
        pay_row.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(pay_row, text="Payment:", font=BODY_BOLD(),
                     text_color=C_TEXT).pack(side="left", padx=(0, 8))
        self.pay_var = ctk.StringVar(value="Cash")
        ctk.CTkComboBox(pay_row, variable=self.pay_var,
                        values=["Cash","Card","UPI","Credit"],
                        width=110, height=36, fg_color=C_BG,
                        border_color=C_BORDER, font=BODY()).pack(side="left")

        act_row = ctk.CTkFrame(scroll, fg_color="transparent")
        act_row.pack(fill="x", pady=(0, 4))

        secondary_button(act_row, "Clear All", icon="🔄",
                         command=self._clear_all, width=100).pack(side="left", padx=(0, 8))
        primary_button(act_row, "Process Order", icon="✅",
                       command=self._process, width=140).pack(side="left", padx=(0, 8))
        ctk.CTkButton(act_row, text="🖨️  Invoice", height=36, width=110,
                      fg_color=C_AMBER, hover_color="#b45309",
                      text_color="white", corner_radius=8, font=BODY_BOLD(),
                      command=self._print_invoice).pack(side="left")

    # ── Medicine data ─────────────────────────────────────────────────────────
    def load_medicines(self):
        for r in self.med_tree.get_children():
            self.med_tree.delete(r)
        for m in self.medicine_manager.get_all_medicines():
            try: price = f"Rs.{float(m.price):.2f}"
            except: price = "Rs.0.00"
            qty = int(m.quantity)
            tag = "out" if qty == 0 else ("low" if qty < 10 else "")
            self.med_tree.insert("", "end", tags=(tag,),
                                 values=(m.id, m.name, m.batch,
                                         m.quantity, price, m.expiry))

    def _search(self, event=None):
        q = self.search_var.get().strip().lower()
        for r in self.med_tree.get_children():
            self.med_tree.delete(r)
        meds = self.medicine_manager.get_all_medicines()
        for m in meds:
            if q and q not in m.name.lower(): continue
            try: price = f"Rs.{float(m.price):.2f}"
            except: price = "Rs.0.00"
            qty = int(m.quantity)
            tag = "out" if qty == 0 else ("low" if qty < 10 else "")
            self.med_tree.insert("", "end", tags=(tag,),
                                 values=(m.id, m.name, m.batch,
                                         m.quantity, price, m.expiry))

    def _on_med_select(self, event):
        sel = self.med_tree.selection()
        if sel:
            v = self.med_tree.item(sel[0])["values"]
            s = int(v[3])
            if s <= 0:
                messagebox.showwarning("Out of Stock", f"{v[1]} is out of stock.")

    # ── Cart ──────────────────────────────────────────────────────────────────
    def _add_to_cart(self):
        sel = self.med_tree.selection()
        if not sel:
            messagebox.showwarning("No Selection","Select a medicine first."); return
        v = self.med_tree.item(sel[0])["values"]
        mid, mname, batch, stock = int(v[0]), v[1], v[2], int(v[3])
        try: qty = int(self.qty_var.get())
        except ValueError:
            messagebox.showwarning("Invalid Qty","Enter a valid quantity."); return
        try: unit = float(str(v[4]).replace("Rs.","").replace(",",""))
        except: unit = 0.0

        if qty <= 0: messagebox.showwarning("Invalid Qty","Qty must be > 0."); return
        if qty > stock: messagebox.showwarning("Stock","Only %d units available." % stock); return

        for i, ci in enumerate(self.cart_items):
            if ci["medicine_id"] == mid and ci["batch_number"] == batch:
                nq = ci["quantity"] + qty
                if nq > stock:
                    messagebox.showwarning("Stock","Total exceeds available stock."); return
                self.cart_items[i]["quantity"] = nq
                self.cart_items[i]["total_price"] = nq * unit
                self._refresh_cart(); return

        self.cart_items.append({"medicine_id":mid,"medicine_name":mname,
                                 "batch_number":batch,"quantity":qty,
                                 "unit_price":unit,"total_price":qty*unit})
        self._refresh_cart()
        self.qty_var.set("1")

    def _remove_from_cart(self):
        sel = self.cart_tree.selection()
        if not sel: messagebox.showwarning("No Selection","Select cart item."); return
        v = self.cart_tree.item(sel[0])["values"]
        self.cart_items = [c for c in self.cart_items
                           if not (c["medicine_name"]==v[0] and c["batch_number"]==v[1])]
        self._refresh_cart()

    def _refresh_cart(self):
        for r in self.cart_tree.get_children():
            self.cart_tree.delete(r)
        for ci in self.cart_items:
            self.cart_tree.insert("", "end", values=(
                ci["medicine_name"], ci["batch_number"], ci["quantity"],
                f"Rs.{ci['unit_price']:.2f}", f"Rs.{ci['total_price']:.2f}"))
        self._update_totals()

    def _update_totals(self):
        sub = sum(c["total_price"] for c in self.cart_items)
        try:   disc = float(self.disc_amt.get().strip() or 0)
        except: disc = 0.0
        disc = max(0.0, disc)
        total = max(0.0, sub - disc)
        self.lbl_sub.configure(text=f"Rs.{sub:,.2f}")
        self.lbl_disc.configure(text=f"Rs.{disc:,.2f}")
        self.lbl_total.configure(text=f"Rs.{total:,.2f}")

    # ── Discount syncing ──────────────────────────────────────────────────────
    def _pct_changed(self, *_):
        if self._disc_lock: return
        self._disc_lock = True
        try:
            pct = float(self.disc_pct.get().strip() or 0)
            sub = sum(c["total_price"] for c in self.cart_items)
            self.disc_amt.set(f"{sub * pct / 100:.2f}")
        except Exception: self.disc_amt.set("")
        finally:
            self._update_totals()
            self._disc_lock = False

    def _amt_changed(self, *_):
        if self._disc_lock: return
        self._disc_lock = True
        try:
            amt = float(self.disc_amt.get().strip() or 0)
            sub = sum(c["total_price"] for c in self.cart_items)
            self.disc_pct.set(f"{(amt/sub*100):.2f}" if sub > 0 else "0")
        except Exception: self.disc_pct.set("")
        finally:
            self._update_totals()
            self._disc_lock = False

    # ── Clear all ─────────────────────────────────────────────────────────────
    def _clear_all(self):
        if self.cart_items and not messagebox.askyesno("Clear","Clear entire order?"): return
        self.cart_items = []
        self._refresh_cart()
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.disc_pct.set(""); self.disc_amt.set("")

    # ── Validation helper ─────────────────────────────────────────────────────
    def _validate_customer(self):
        name  = self.name_entry.get().strip() or "Walk-in Customer"
        phone = self.phone_entry.get().strip()
        if name != "Walk-in Customer":
            if len(name) > 25:
                messagebox.showerror("Validation","Name max 25 chars."); return None, None
            if not name.replace(" ","").isalpha():
                messagebox.showerror("Validation","Name: letters/spaces only."); return None, None
        if phone:
            chk = phone[1:] if phone.startswith("+") else phone
            if not chk.isdigit():
                messagebox.showerror("Validation","Phone: digits (optional leading +)."); return None, None
        return name, phone

    # ── Process order ─────────────────────────────────────────────────────────
    def _process(self):
        if not self.cart_items:
            messagebox.showwarning("Empty Cart","Add items first."); return
        name, phone = self._validate_customer()
        if name is None: return
        try:
            disc = float(self.disc_amt.get().strip() or 0)
        except ValueError: messagebox.showerror("Validation","Invalid discount."); return

        self.sale_manager.current_sale_items = []
        for ci in self.cart_items:
            self.sale_manager.add_to_cart(medicine_id=ci["medicine_id"],
                                           medicine_name=ci["medicine_name"],
                                           batch=ci["batch_number"],
                                           quantity=ci["quantity"],
                                           unit_price=ci["unit_price"])
        try:
            res = self.sale_manager.process_sale(
                customer_info={"name": name, "phone": phone or None},
                discount=disc, payment_method=self.pay_var.get())
            messagebox.showinfo("Order Complete",
                                f"✅ Invoice: {res['invoice_number']}\n"
                                f"Total: Rs.{res['net_amount']:.2f}")
            self._clear_all()
            self.sale_manager.clear_cart()
            self.load_medicines()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.sale_manager.clear_cart()

    # ── Print invoice ─────────────────────────────────────────────────────────
    def _print_invoice(self):
        if not self.cart_items:
            messagebox.showwarning("Empty Cart","Add items first."); return
        name, phone = self._validate_customer()
        if name is None: return
        try: disc = float(self.disc_amt.get().strip() or 0)
        except: disc = 0.0

        sub   = sum(c["total_price"] for c in self.cart_items)
        total = max(0.0, sub - disc)

        win = ctk.CTkToplevel(self)
        win.title("Invoice Preview")
        win.geometry("480x580")
        win.configure(fg_color=C_SURFACE)
        win.grab_set()

        from tkinter import Text
        txt = Text(win, font=("Consolas", 10), bg=C_SURFACE,
                   fg=C_TEXT, relief="flat", padx=20, pady=16)
        txt.pack(fill="both", expand=True)

        lines = [
            "=" * 44,
            "       PHARMACY PRO  —  INVOICE",
            "=" * 44,
            f"  Customer : {name}",
            f"  Phone    : {phone or 'N/A'}",
            f"  Date     : {datetime.datetime.now():%Y-%m-%d %H:%M}",
            f"  Payment  : {self.pay_var.get()}",
            "-" * 44,
        ]
        for ci in self.cart_items:
            lines.append(f"  {ci['medicine_name']} ({ci['batch_number']})")
            lines.append(f"    {ci['quantity']} x Rs.{ci['unit_price']:.2f}"
                         f"  =  Rs.{ci['total_price']:.2f}")
        lines += [
            "-" * 44,
            f"  Subtotal : Rs.{sub:,.2f}",
            f"  Discount : Rs.{disc:,.2f}",
            "  " + "─" * 30,
            f"  TOTAL    : Rs.{total:,.2f}",
            "=" * 44,
            "     Thank you for your purchase!",
            "=" * 44,
        ]
        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")

        primary_button(win, "Close", command=win.destroy, width=120).pack(pady=12)