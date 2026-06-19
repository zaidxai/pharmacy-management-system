# ui/reports_page.py
import customtkinter as ctk
from tkinter import ttk, messagebox
from backend.medicine_manager import MedicineManager
from backend.sale_manager import SaleManager
from datetime import datetime, timedelta
import time
from ui.theme import *


class ReportsPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller = controller
        self.medicine_manager = (controller.medicine_manager
                                 if hasattr(controller,"medicine_manager")
                                 else MedicineManager())
        self.sale_manager = (controller.sale_manager
                             if hasattr(controller,"sale_manager")
                             else SaleManager())
        self._build()
        self.load_all_reports()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        page_header(self, "📊  Comprehensive Reports",
                    subtitle="Stock, sales, performance and inventory health")

        # ── Date filter bar ───────────────────────────────────────────────────
        fbar = ctk.CTkFrame(self, fg_color=C_SURFACE, corner_radius=0, height=56)
        fbar.pack(fill="x")
        ctk.CTkFrame(self, height=1, fg_color=C_BORDER, corner_radius=0).pack(fill="x")

        inner = ctk.CTkFrame(fbar, fg_color="transparent")
        inner.pack(side="left", fill="y", padx=20, pady=10)

        ctk.CTkLabel(inner, text="From:", font=BODY(),
                     text_color=C_TEXT_SECONDARY).pack(side="left", padx=(0,4))
        self.start_var = ctk.StringVar(
            value=(datetime.now()-timedelta(days=30)).strftime("%Y-%m-%d"))
        ctk.CTkEntry(inner, textvariable=self.start_var, width=110, height=34,
                     fg_color=C_BG, border_color=C_BORDER, font=BODY()).pack(
            side="left", padx=(0,14))

        ctk.CTkLabel(inner, text="To:", font=BODY(),
                     text_color=C_TEXT_SECONDARY).pack(side="left", padx=(0,4))
        self.end_var = ctk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ctk.CTkEntry(inner, textvariable=self.end_var, width=110, height=34,
                     fg_color=C_BG, border_color=C_BORDER, font=BODY()).pack(
            side="left", padx=(0,14))

        for lbl, key in [("Today","today"),("7 Days","week"),("This Month","month")]:
            secondary_button(inner, lbl,
                             command=lambda k=key: self._quick(k),
                             width=86).pack(side="left", padx=2)

        right = ctk.CTkFrame(fbar, fg_color="transparent")
        right.pack(side="right", fill="y", padx=20, pady=10)
        primary_button(right, "Apply", icon="🔍",
                       command=self.load_all_reports, width=90).pack(side="left", padx=(0,8))
        secondary_button(right, "Refresh All", icon="⟳",
                         command=self.load_all_reports, width=110).pack(side="left", padx=(0,8))
        ctk.CTkButton(right, text="📤  Export", height=36, width=90,
                      fg_color=C_AMBER, hover_color="#b45309",
                      text_color="white", corner_radius=8, font=BODY_BOLD(),
                      command=self._export).pack(side="left")

        # ── Notebook ──────────────────────────────────────────────────────────
        apply_notebook_style()
        nb = ttk.Notebook(self, style="Ph.TNotebook")
        nb.pack(fill="both", expand=True, padx=20, pady=(12, 16))

        tabs = [
            ("📦  Stock Reports",    self._tab_stock),
            ("💰  Sales Reports",    self._tab_sales),
            ("📈  Performance",      self._tab_perf),
            ("🏥  Inventory Health", self._tab_health),
        ]
        for label, builder in tabs:
            frm = ctk.CTkFrame(nb, fg_color=C_SURFACE, corner_radius=0)
            nb.add(frm, text=label)
            builder(frm)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _quick(self, period):
        today = datetime.now()
        if period == "today":
            s = e = today
        elif period == "week":
            s, e = today-timedelta(days=7), today
        elif period == "month":
            s, e = today.replace(day=1), today
        else:
            s = e = today
        self.start_var.set(s.strftime("%Y-%m-%d"))
        self.end_var.set(e.strftime("%Y-%m-%d"))
        self.load_all_reports()

    def _tree(self, parent, cols, widths, height=10):
        sn = apply_table_style("Rep.Treeview")
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=14, pady=(4, 14))
        t = ttk.Treeview(tf, columns=cols, show="headings",
                         height=height, style=sn)
        for c, w in zip(cols, widths):
            t.heading(c, text=c)
            t.column(c, width=w, anchor="center")
        t.tag_configure("odd",  background="#f8fafc")
        t.tag_configure("even", background="#ffffff")
        ys = ttk.Scrollbar(tf, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=ys.set)
        t.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        tf.grid_rowconfigure(0, weight=1)
        tf.grid_columnconfigure(0, weight=1)
        return t

    def _section(self, parent, title):
        ctk.CTkLabel(parent, text=title, font=H3(),
                     text_color=C_TEXT).pack(anchor="w", padx=14, pady=(12, 4))
        ctk.CTkFrame(parent, height=1, fg_color=C_BORDER).pack(fill="x", padx=14, pady=(0, 4))

    # ── Tab: Stock ────────────────────────────────────────────────────────────
    def _tab_stock(self, parent):
        self._section(parent, "🏆  Top Selling Medicines")
        self.top_tree = self._tree(
            parent,
            ("Medicine","Batch","Qty Sold","Revenue","Stock Left"),
            [180, 110, 90, 120, 90])

    # ── Tab: Sales ────────────────────────────────────────────────────────────
    def _tab_sales(self, parent):
        body = ctk.CTkFrame(parent, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0,8))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=(0,8))
        right2= ctk.CTkFrame(body, fg_color="transparent")
        right2.grid(row=1, column=1, sticky="nsew")

        self._section(left, "📅  Monthly Summary")
        self.monthly_tree = self._tree(
            left, ("Month","Orders","Revenue","Avg. Order"),
            [120, 80, 120, 110])

        self._section(right, "💳  Payment Methods")
        self.payment_tree = self._tree(
            right, ("Method","Count","Amount","%"),
            [100, 70, 110, 70], height=6)

        self._section(right2, "👥  Top Customers")
        self.cust_tree = self._tree(
            right2, ("Customer","Purchases","Total Spent","Last"),
            [140, 80, 110, 100], height=6)

    # ── Tab: Performance ──────────────────────────────────────────────────────
    def _tab_perf(self, parent):
        self._section(parent, "📊  Daily Sales Trend")
        self.trend_tree = self._tree(
            parent,
            ("Date","Orders","Revenue","Cash","Card","UPI"),
            [110, 80, 120, 110, 110, 110])

    # ── Tab: Health ───────────────────────────────────────────────────────────
    def _tab_health(self, parent):
        body = ctk.CTkFrame(parent, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        left  = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0,8), pady=(0,8))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=(0,8))
        bot   = ctk.CTkFrame(body, fg_color="transparent")
        bot.grid(row=1, column=0, sticky="nsew", padx=(0,8))

        self._section(left,  "❌  Expired Medicines")
        self.exp_tree = self._tree(
            left, ("Name","Batch","Qty","Price","Expiry"),
            [160, 110, 70, 90, 110])

        self._section(right, "⏳  Near Expiry (30 days)")
        self.near_tree = self._tree(
            right, ("Name","Batch","Qty","Price","Expiry","Days Left"),
            [140, 100, 70, 90, 100, 80])

        self._section(bot,   "🛑  Low Stock (<10)")
        self.low_tree = self._tree(
            bot, ("Name","Batch","Qty","Price","Expiry","Status"),
            [160, 110, 70, 90, 110, 90])

    # ── Load all data ─────────────────────────────────────────────────────────
    def load_all_reports(self):
        start = self.start_var.get()
        end   = self.end_var.get()

        trees = [self.top_tree, self.monthly_tree, self.payment_tree,
                 self.cust_tree, self.trend_tree, self.exp_tree,
                 self.near_tree, self.low_tree]
        for t in trees:
            for r in t.get_children(): t.delete(r)

        try:
            # Top selling
            for i, m in enumerate(
                    self.sale_manager.get_top_selling_medicines(10, start, end)):
                tag = "odd" if i%2 else "even"
                self.top_tree.insert("","end",tags=(tag,), values=(
                    m[0],m[1],m[2],f"Rs.{m[3]:,.2f}",m[4]))

            # Monthly
            for i, s in enumerate(self.sale_manager.get_monthly_sales_summary()):
                tag = "odd" if i%2 else "even"
                self.monthly_tree.insert("","end",tags=(tag,), values=(
                    s[0],s[1] or 0,f"Rs.{s[2] or 0:,.2f}",
                    f"Rs.{s[3] or 0:,.2f}"))

            # Payment
            for i, p in enumerate(
                    self.sale_manager.get_payment_method_summary(start, end)):
                tag = "odd" if i%2 else "even"
                self.payment_tree.insert("","end",tags=(tag,), values=(
                    p[0],p[1] or 0,f"Rs.{p[2] or 0:,.2f}",
                    f"{p[3] or 0:.1f}%"))

            # Customers
            for i, c in enumerate(self.sale_manager.get_customer_summary(10)):
                tag = "odd" if i%2 else "even"
                self.cust_tree.insert("","end",tags=(tag,), values=(
                    c[0],c[1] or 0,f"Rs.{c[2] or 0:,.2f}",
                    (c[3] or "")[:10]))

            # Trend
            for i, d in enumerate(self.sale_manager.get_daily_sales_trend(30)):
                tag = "odd" if i%2 else "even"
                self.trend_tree.insert("","end",tags=(tag,), values=(
                    d[0],d[1] or 0,f"Rs.{d[2] or 0:,.2f}",
                    f"Rs.{d[3] or 0:,.2f}",f"Rs.{d[4] or 0:,.2f}",
                    f"Rs.{d[5] or 0:,.2f}"))

            # Health
            today = datetime.now()
            for m in self.medicine_manager.get_all_medicines():
                try:
                    exp = datetime.strptime(m.expiry, "%Y-%m-%d")
                    if exp < today:
                        self.exp_tree.insert("","end", values=(
                            m.name,m.batch,m.quantity,
                            f"Rs.{float(m.price):.2f}",m.expiry))
                except Exception: pass

            for m in self.medicine_manager.get_near_expiry_medicines(30):
                try:
                    days = (datetime.strptime(m.expiry,"%Y-%m-%d")-today).days
                    self.near_tree.insert("","end", values=(
                        m.name,m.batch,m.quantity,
                        f"Rs.{float(m.price):.2f}",m.expiry,days))
                except Exception: pass

            for m in self.medicine_manager.get_low_stock_medicines():
                qty = int(m.quantity)
                status = "CRITICAL" if qty < 5 else "LOW"
                self.low_tree.insert("","end", values=(
                    m.name,m.batch,m.quantity,
                    f"Rs.{float(m.price):.2f}",m.expiry,status))

        except Exception as exc:
            messagebox.showerror("Reports Error", str(exc))

    # ── Export ────────────────────────────────────────────────────────────────
    def _export(self):
        try:
            from tkinter import filedialog
            import csv
            fn = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV","*.csv")])
            if not fn: return
            with open(fn,"w",newline="",encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Pharmacy Pro — Reports",
                             datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                w.writerow([])
                for label, tree in [
                    ("TOP SELLING", self.top_tree),
                    ("MONTHLY SUMMARY", self.monthly_tree),
                    ("PAYMENT METHODS", self.payment_tree),
                ]:
                    w.writerow([label])
                    for iid in tree.get_children():
                        w.writerow(tree.item(iid)["values"])
                    w.writerow([])
            messagebox.showinfo("Exported", f"Saved to {fn}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))

    def refresh(self):
        self.load_all_reports()