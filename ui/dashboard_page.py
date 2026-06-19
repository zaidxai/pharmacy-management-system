# ui/dashboard_page.py
# Light-mode dashboard: KPI row → Today overview + Quick actions → Recent sales + Low stock

import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import datetime
from backend.medicine_manager import MedicineManager
from backend.sale_manager import SaleManager
from backend.database import Database
from ui.theme import *


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller = controller
        self.medicine_manager = MedicineManager()
        self.sale_manager     = SaleManager()
        self.db               = Database()
        self._build()
        self.refresh_data()
        self.after(300_000, self.refresh_data)

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        # Header
        hdr = page_header(self, "🏥  Dashboard",
                          subtitle="Live overview of today's pharmacy operations")

        # Refresh + date on right side of header
        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.pack(side="right", padx=20, pady=12)
        self.date_lbl = ctk.CTkLabel(right, text="",
                                     font=BODY(), text_color=C_TEXT_MUTED)
        self.date_lbl.pack(side="left", padx=(0, 12))
        primary_button(right, "Refresh", command=self.refresh_data,
                       icon="⟳", width=100).pack(side="left")

        # Scrollable body
        body = ctk.CTkScrollableFrame(self, fg_color=C_BG, corner_radius=0,
                                      scrollbar_button_color=C_BORDER,
                                      scrollbar_button_hover_color=C_BORDER_FOCUS)
        body.pack(fill="both", expand=True)

        pad = ctk.CTkFrame(body, fg_color="transparent")
        pad.pack(fill="both", expand=True, padx=24, pady=20)

        # ── KPI row ───────────────────────────────────────────────────────────
        kpi_row = ctk.CTkFrame(pad, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, 20))

        kpi_defs = [
            ("💊", "Total Medicines",  C_BLUE,    C_BLUE_LIGHT,   "kpi_total"),
            ("⚠️",  "Low Stock",       C_RED,     C_RED_LIGHT,    "kpi_low"),
            ("📅", "Near Expiry",      C_AMBER,   C_AMBER_LIGHT,  "kpi_expiry"),
            ("💰", "Today's Revenue",  C_PRIMARY, C_PRIMARY_LIGHT,"kpi_revenue"),
        ]
        for col, (icon, title, accent, bg_a, attr) in enumerate(kpi_defs):
            c = KPICard(kpi_row, icon=icon, title=title,
                        accent=accent, bg_accent=bg_a)
            c.grid(row=0, column=col, sticky="nsew",
                   padx=(0 if col == 0 else 14, 0))
            kpi_row.grid_columnconfigure(col, weight=1)
            setattr(self, attr, c)

        # ── Middle row ────────────────────────────────────────────────────────
        mid = ctk.CTkFrame(pad, fg_color="transparent")
        mid.pack(fill="x", pady=(0, 20))
        mid.grid_columnconfigure(0, weight=3)
        mid.grid_columnconfigure(1, weight=2)

        today_card = card(mid)
        today_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        section_label(today_card, "📈  Today's Sales Overview")
        self._build_today(today_card)

        qa_card = card(mid)
        qa_card.grid(row=0, column=1, sticky="nsew")
        section_label(qa_card, "⚡  Quick Actions")
        self._build_qa(qa_card)

        # ── Bottom row ────────────────────────────────────────────────────────
        bot = ctk.CTkFrame(pad, fg_color="transparent")
        bot.pack(fill="both", expand=True)
        bot.grid_columnconfigure(0, weight=3)
        bot.grid_columnconfigure(1, weight=2)

        rec_card = card(bot)
        rec_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        section_label(rec_card, "🛍️  Recent Sales")
        self._build_table(rec_card)

        stk_card = card(bot)
        stk_card.grid(row=0, column=1, sticky="nsew")
        section_label(stk_card, "⚠️  Low Stock Alerts")
        self._build_stock(stk_card)

    # ── Today overview ────────────────────────────────────────────────────────
    def _build_today(self, parent):
        g = ctk.CTkFrame(parent, fg_color="transparent")
        g.pack(fill="x", padx=16, pady=(0, 14))

        self._today_rows: dict[str, ctk.CTkLabel] = {}
        rows = [
            ("Total Orders",    "0 orders",  C_PRIMARY),
            ("Revenue",         "Rs.0.00",   C_BLUE),
            ("Items Sold",      "0 items",   C_PURPLE),
            ("Average Order",   "Rs.0.00",   C_AMBER),
            ("Best Selling",    "N/A",       C_TEXT_SECONDARY),
            ("Payment Methods", "Cash: 0",   C_TEXT_SECONDARY),
            ("Peak Hour",       "N/A",       C_RED),
        ]
        for lbl, default, color in rows:
            row = ctk.CTkFrame(g, fg_color="transparent")
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=lbl, font=BODY(),
                         text_color=C_TEXT_SECONDARY, width=130,
                         anchor="w").pack(side="left")
            v = ctk.CTkLabel(row, text=default,
                             font=BODY_BOLD(), text_color=color)
            v.pack(side="left", padx=(8, 0))
            self._today_rows[lbl] = v

    def _set_today(self, key, val):
        if key in self._today_rows:
            self._today_rows[key].configure(text=val)

    # ── Quick actions ─────────────────────────────────────────────────────────
    def _build_qa(self, parent):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        btns = [
            ("🛒  New Sale",       "OrderPage",       C_PRIMARY,  C_PRIMARY_DARK),
            ("💊  Add Medicine",   "MedicinePage",    C_BLUE,     "#2563eb"),
            ("📊  View Reports",   "ReportsPage",     C_AMBER,    "#b45309"),
            ("📈  Sales History",  "SalesHistoryPage",C_GREEN,    "#059669"),
        ]
        for text, page, fg, hov in btns:
            ctk.CTkButton(f, text=text, height=44,
                          fg_color=fg, hover_color=hov,
                          corner_radius=9, font=BODY_BOLD(),
                          text_color="white",
                          command=lambda p=page: self.controller.show_page(p)
                          ).pack(fill="x", pady=5)

    # ── Recent sales table ────────────────────────────────────────────────────
    def _build_table(self, parent):
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        sname = apply_table_style("Dash.Treeview")
        cols = ("Time", "Invoice", "Customer", "Items", "Amount", "Payment")
        self.rec_tree = ttk.Treeview(tf, columns=cols, show="headings",
                                     height=8, style=sname)
        widths = [60, 95, 120, 50, 95, 70]
        for col, w in zip(cols, widths):
            self.rec_tree.heading(col, text=col)
            self.rec_tree.column(col, width=w, anchor="center")

        self.rec_tree.tag_configure("odd",  background="#f8fafc")
        self.rec_tree.tag_configure("even", background="#ffffff")
        self._hover_row = None
        self.rec_tree.bind("<Motion>", self._hover)

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.rec_tree.yview)
        self.rec_tree.configure(yscrollcommand=vsb.set)
        self.rec_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def _hover(self, e):
        row = self.rec_tree.identify_row(e.y)
        if row != self._hover_row:
            if self._hover_row:
                idx = self.rec_tree.index(self._hover_row)
                self.rec_tree.item(self._hover_row,
                                   tags=("odd" if idx % 2 else "even",))
            if row:
                self.rec_tree.tag_configure("hov", background=C_PRIMARY_LIGHT)
                self.rec_tree.item(row, tags=("hov",))
            self._hover_row = row

    # ── Low stock list ────────────────────────────────────────────────────────
    def _build_stock(self, parent):
        self._stock_sf = ctk.CTkScrollableFrame(parent, fg_color="transparent",
                                                height=220)
        self._stock_sf.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        self._stock_widgets: list = []

    def _add_stock_row(self, name: str, qty: int):
        clr = C_RED if qty <= 5 else C_AMBER
        bg  = C_RED_LIGHT if qty <= 5 else C_AMBER_LIGHT

        row = ctk.CTkFrame(self._stock_sf, fg_color=C_BG,
                           corner_radius=8, height=38, border_width=1,
                           border_color=C_BORDER)
        row.pack(fill="x", pady=3)
        row.pack_propagate(False)

        ctk.CTkLabel(row, text="●", font=ctk.CTkFont(size=8),
                     text_color=clr).pack(side="left", padx=(12, 6))
        ctk.CTkLabel(row, text=name, font=BODY(),
                     text_color=C_TEXT, anchor="w").pack(side="left",
                                                          fill="x", expand=True)
        badge_lbl = ctk.CTkLabel(row, text=f" {qty} left ",
                                 font=ctk.CTkFont(family=FONT, size=9, weight="bold"),
                                 text_color=clr, fg_color=bg, corner_radius=20)
        badge_lbl.pack(side="right", padx=10)

        row.bind("<Button-1>",
                 lambda e: self.controller.show_page("MedicinePage"))
        self._stock_widgets.append(row)

    # ── Data refresh ──────────────────────────────────────────────────────────
    def refresh_data(self):
        try:
            self.date_lbl.configure(
                text=datetime.now().strftime("%A, %d %B %Y"))

            meds = self.medicine_manager.get_all_medicines()
            today_dt = datetime.now().date()

            total    = len(meds)
            low_cnt  = sum(1 for m in meds if m.quantity < 10)
            exp_cnt  = sum(1 for m in meds
                           if 0 <= self._days_exp(m.expiry) <= 30)

            self.kpi_total.update(str(total))
            self.kpi_low.update(str(low_cnt))
            self.kpi_expiry.update(str(exp_cnt))

            today_s = datetime.now().strftime("%Y-%m-%d")
            daily   = self.db.get_daily_sales(today_s)

            if daily:
                orders, revenue, items = (daily[0] or 0, daily[1] or 0, daily[2] or 0)
                avg = revenue / orders if orders else 0

                self.kpi_revenue.update(f"Rs.{revenue:,.0f}")
                self._set_today("Total Orders",    f"{orders} orders")
                self._set_today("Revenue",         f"Rs.{revenue:,.2f}")
                self._set_today("Items Sold",      f"{items} items")
                self._set_today("Average Order",   f"Rs.{avg:,.2f}")
                self._set_today("Best Selling",    self.db.get_best_selling_today())
                self._set_today("Payment Methods", self.db.get_payment_summary_today())
            else:
                self.kpi_revenue.update("Rs.0")
                for k, v in [("Total Orders","0 orders"),("Revenue","Rs.0.00"),
                              ("Items Sold","0 items"),("Average Order","Rs.0.00"),
                              ("Best Selling","N/A"),("Payment Methods","Cash: 0")]:
                    self._set_today(k, v)

            self._load_recent()
            self._load_stock()
            self.after(300_000, self.refresh_data)

        except Exception as exc:
            messagebox.showerror("Dashboard", f"Refresh failed:\n{exc}")

    @staticmethod
    def _days_exp(s):
        try:
            return (datetime.strptime(s, "%Y-%m-%d").date() - datetime.now().date()).days
        except Exception:
            return -999

    def _load_recent(self):
        for r in self.rec_tree.get_children():
            self.rec_tree.delete(r)
        try:
            sales = self.db.get_todays_sales_with_items()
            for i, s in enumerate(sales[:12]):
                tag = "odd" if i % 2 else "even"
                t   = s[7][11:16] if len(s) > 7 and s[7] else "—"
                inv = s[1] if len(s) > 1 else "—"
                cus = (s[2] or "Walk-in")
                cus = cus[:14] + "…" if len(cus) > 15 else cus
                qty = s[9] if len(s) > 9 else "0"
                amt = f"Rs.{s[5]:,.2f}" if len(s) > 5 and s[5] else "Rs.0.00"
                pay = s[6] if len(s) > 6 else "Cash"
                self.rec_tree.insert("", "end", tags=(tag,),
                                     values=(t, inv, cus, qty, amt, pay))
        except Exception:
            try:
                for i, s in enumerate(self.sale_manager.get_todays_sales()[:12]):
                    tag = "odd" if i % 2 else "even"
                    t   = s[7][11:16] if len(s) > 7 and s[7] else "—"
                    amt = f"Rs.{s[5]:,.2f}" if len(s) > 5 else "Rs.0.00"
                    self.rec_tree.insert("", "end", tags=(tag,),
                                         values=(t, s[1] if len(s)>1 else "—",
                                                 (s[2] or "Walk-in")[:15],
                                                 "—", amt,
                                                 s[6] if len(s)>6 else "Cash"))
            except Exception:
                self.rec_tree.insert("", "end",
                                     values=("No sales today","","","","",""))

    def _load_stock(self):
        for w in self._stock_widgets:
            w.destroy()
        self._stock_widgets.clear()
        try:
            meds = self.sale_manager.get_low_stock_medicines(threshold=10)
            if not meds:
                ok = ctk.CTkLabel(self._stock_sf,
                                  text="✅  All medicines have sufficient stock",
                                  font=BODY(), text_color=C_PRIMARY)
                ok.pack(anchor="w", pady=8)
                self._stock_widgets.append(ok)
                return
            for m in meds[:14]:
                self._add_stock_row(m[1], m[3])
            if len(meds) > 14:
                more = ctk.CTkLabel(self._stock_sf,
                                    text=f"…and {len(meds)-14} more",
                                    font=SMALL(), text_color=C_TEXT_MUTED)
                more.pack(anchor="w", padx=4)
                self._stock_widgets.append(more)
        except Exception:
            pass