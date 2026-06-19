# ui/sales_history.py
import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import sqlite3
from tkcalendar import DateEntry
from ui.theme import *


class SalesHistoryPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller = controller

        if hasattr(controller, "medicine_manager"):
            self.medicine_manager = controller.medicine_manager
        if hasattr(controller, "sale_manager"):
            self.sale_manager = controller.sale_manager
        else:
            try:
                from backend.sale_manager import SaleManager
                self.sale_manager = SaleManager()
            except ImportError:
                self.sale_manager = None

        self._build()
        self.load_sales()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        page_header(self, "📈  Sales History",
                    subtitle="Detailed transaction records and analytics")

        # ── Filter bar ────────────────────────────────────────────────────────
        fbar = ctk.CTkFrame(self, fg_color=C_SURFACE,
                            corner_radius=0, height=58,
                            border_width=0)
        fbar.pack(fill="x")
        ctk.CTkFrame(self, height=1, fg_color=C_BORDER, corner_radius=0).pack(fill="x")

        inner = ctk.CTkFrame(fbar, fg_color="transparent")
        inner.pack(side="left", fill="y", padx=20, pady=10)

        ctk.CTkLabel(inner, text="From:", font=BODY(),
                     text_color=C_TEXT_SECONDARY).pack(side="left", padx=(0, 4))
        self.start_var = ctk.StringVar(
            value=(datetime.now()-timedelta(days=30)).strftime("%Y-%m-%d"))
        self.start_cal = DateEntry(inner, width=11,
                                   background=C_PRIMARY, foreground="white",
                                   date_pattern="yyyy-mm-dd",
                                   textvariable=self.start_var)
        self.start_cal.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(inner, text="To:", font=BODY(),
                     text_color=C_TEXT_SECONDARY).pack(side="left", padx=(0, 4))
        self.end_var = ctk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.end_cal = DateEntry(inner, width=11,
                                 background=C_PRIMARY, foreground="white",
                                 date_pattern="yyyy-mm-dd",
                                 textvariable=self.end_var)
        self.end_cal.pack(side="left", padx=(0, 14))

        # Quick filters
        for lbl, key in [("Today","today"),("Yesterday","yesterday"),
                          ("7 Days","week"),("This Month","month"),
                          ("Last Month","last_month")]:
            secondary_button(inner, lbl, command=lambda k=key: self._quick(k),
                             width=86).pack(side="left", padx=2)

        right = ctk.CTkFrame(fbar, fg_color="transparent")
        right.pack(side="right", padx=20, pady=10)
        primary_button(right, "Apply", icon="🔍",
                       command=self.load_sales, width=90).pack(side="left", padx=(0, 8))
        secondary_button(right, "Export CSV", icon="📤",
                         command=self._export, width=110).pack(side="left")

        # ── KPI strip ─────────────────────────────────────────────────────────
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.pack(fill="x", padx=20, pady=14)

        defs = [
            ("💰","Total Revenue",  C_PRIMARY, C_PRIMARY_LIGHT, "kpi_rev"),
            ("🛍️","Total Orders",   C_BLUE,    C_BLUE_LIGHT,    "kpi_ord"),
            ("📦","Items Sold",     C_PURPLE,  C_PURPLE_LIGHT,  "kpi_items"),
            ("📊","Avg. Order",     C_AMBER,   C_AMBER_LIGHT,   "kpi_avg"),
        ]
        for col, (icon, title, acc, bg, attr) in enumerate(defs):
            c = KPICard(kpi_row, icon=icon, title=title,
                        accent=acc, bg_accent=bg)
            c.grid(row=0, column=col, sticky="nsew",
                   padx=(0 if col==0 else 12, 0))
            kpi_row.grid_columnconfigure(col, weight=1)
            setattr(self, attr, c)

        # ── Notebook ──────────────────────────────────────────────────────────
        apply_notebook_style()
        nb = ttk.Notebook(self, style="Ph.TNotebook")
        nb.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        tabs = [
            ("📋  Sales History", self._build_sales_tab),
            ("📈  Daily Summary", self._build_daily_tab),
            ("🏆  Top Products",  self._build_products_tab),
            ("💳  Payments",      self._build_payment_tab),
        ]
        for label, builder in tabs:
            frm = ctk.CTkFrame(nb, fg_color=C_SURFACE, corner_radius=0)
            nb.add(frm, text=label)
            builder(frm)

    # ── Tab builders ──────────────────────────────────────────────────────────
    def _make_tree(self, parent, cols, widths):
        sname = apply_table_style("Hist.Treeview")
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=16, pady=12)
        tree = ttk.Treeview(tf, columns=cols, show="headings",
                            height=14, style=sname)
        for c, w in zip(cols, widths):
            tree.heading(c, text=c)
            tree.column(c, width=w, anchor="center")
        tree.tag_configure("odd",  background="#f8fafc")
        tree.tag_configure("even", background="#ffffff")
        ys = ttk.Scrollbar(tf, orient="vertical", command=tree.yview)
        xs = ttk.Scrollbar(tf, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        tf.grid_rowconfigure(0, weight=1)
        tf.grid_columnconfigure(0, weight=1)
        return tree

    def _build_sales_tab(self, parent):
        self.sales_tree = self._make_tree(
            parent,
            ("ID","Invoice","Date & Time","Customer","Items",
             "Total","Discount","Net","Payment"),
            (0, 120, 140, 130, 55, 100, 80, 100, 80))
        self.sales_tree.column("ID", width=0, stretch=False)

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 12))
        secondary_button(btn_row, "View Details",
                         command=self._view_details, width=110).pack(side="left", padx=(0, 8))
        secondary_button(btn_row, "Print Receipt",
                         command=self._print_receipt, width=110).pack(side="left", padx=(0, 8))
        danger_button(btn_row, "🔄 Refund",
                      command=self._refund, width=90).pack(side="left")
        self.sales_tree.bind("<Double-1>", lambda e: self._view_details())

    def _build_daily_tab(self, parent):
        self.daily_tree = self._make_tree(
            parent,
            ("Date","Orders","Items Sold","Revenue","Avg. Order"),
            [120, 80, 100, 120, 110])

    def _build_products_tab(self, parent):
        self.prod_tree = self._make_tree(
            parent,
            ("Medicine","Batch","Qty Sold","Revenue","Stock Left"),
            [180, 110, 90, 110, 90])

    def _build_payment_tab(self, parent):
        self.pay_tree = self._make_tree(
            parent,
            ("Payment Method","Count","Amount","Percentage"),
            [150, 80, 120, 100])

    # ── Date quick filters ────────────────────────────────────────────────────
    def _quick(self, period):
        today = datetime.now()
        if period == "today":
            s = e = today
        elif period == "yesterday":
            s = e = today - timedelta(days=1)
        elif period == "week":
            s, e = today - timedelta(days=7), today
        elif period == "month":
            s, e = today.replace(day=1), today
        elif period == "last_month":
            e = today.replace(day=1) - timedelta(days=1)
            s = e.replace(day=1)
        else:
            s = e = today
        self.start_var.set(s.strftime("%Y-%m-%d"))
        self.end_var.set(e.strftime("%Y-%m-%d"))
        self.load_sales()

    # ── Data load ─────────────────────────────────────────────────────────────
    def load_sales(self):
        if not self.sale_manager:
            messagebox.showerror("Error","Sale manager unavailable."); return
        start = self.start_var.get()
        end   = self.end_var.get()

        for tree in (self.sales_tree, self.daily_tree,
                     self.prod_tree, self.pay_tree):
            for r in tree.get_children():
                tree.delete(r)

        try:
            sales = self.sale_manager.get_sales_by_date_range(start, end)
            total_rev = total_ord = total_items = 0
            daily: dict = {}

            for s in sales:
                if len(s) >= 4:
                    dt, oc, amt, ic = s[0], s[1] or 0, s[2] or 0, s[3] or 0
                    total_rev += amt; total_ord += oc; total_items += ic
                    daily.setdefault(dt, {"orders":0,"amount":0,"items":0})
                    daily[dt]["orders"] += oc
                    daily[dt]["amount"] += amt
                    daily[dt]["items"]  += ic

            avg = total_rev / total_ord if total_ord else 0
            self.kpi_rev.update(f"Rs.{total_rev:,.0f}")
            self.kpi_ord.update(str(total_ord))
            self.kpi_items.update(str(total_items))
            self.kpi_avg.update(f"Rs.{avg:,.2f}")

            self._load_detail(start, end)

            for i, (dt, d) in enumerate(sorted(daily.items(), reverse=True)):
                tag = "odd" if i%2 else "even"
                a2 = d["amount"]/d["orders"] if d["orders"] else 0
                self.daily_tree.insert("","end",tags=(tag,), values=(
                    dt, d["orders"], d["items"],
                    f"Rs.{d['amount']:,.2f}", f"Rs.{a2:,.2f}"))

            self._load_products(start, end)
            self._load_payments(start, end)

        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _load_detail(self, start, end):
        try:
            conn = sqlite3.connect("pharmacy.db")
            cur  = conn.cursor()
            cur.execute("""
                SELECT s.id,s.invoice_number,s.customer_name,s.sale_date,
                       s.total_amount,s.discount,s.net_amount,s.payment_method,
                       COUNT(si.id)
                FROM sales s LEFT JOIN sale_items si ON s.id=si.sale_id
                WHERE DATE(s.sale_date) BETWEEN ? AND ?
                GROUP BY s.id ORDER BY s.sale_date DESC
            """, (start, end))
            for i, row in enumerate(cur.fetchall()):
                tag = "odd" if i%2 else "even"
                dt  = str(row[3])
                dt  = (dt[:10]+" "+dt[11:16]) if " " in dt else dt
                self.sales_tree.insert("","end",tags=(tag,), values=(
                    row[0], row[1], dt, row[2], row[8],
                    f"Rs.{row[4]:,.2f}", f"Rs.{row[5]:,.2f}",
                    f"Rs.{row[6]:,.2f}", row[7]))
            conn.close()
        except Exception as exc:
            messagebox.showerror("Detail Load Error", str(exc))

    def _load_products(self, start, end):
        try:
            conn = sqlite3.connect("pharmacy.db")
            cur  = conn.cursor()
            cur.execute("""
                SELECT si.medicine_name,si.batch_number,
                       SUM(si.quantity),SUM(si.total_price),m.quantity
                FROM sale_items si
                JOIN sales s ON si.sale_id=s.id
                JOIN medicines m ON si.medicine_id=m.id AND si.batch_number=m.batch
                WHERE DATE(s.sale_date) BETWEEN ? AND ?
                GROUP BY si.medicine_id,si.batch_number
                ORDER BY 3 DESC LIMIT 20
            """, (start, end))
            for i, row in enumerate(cur.fetchall()):
                tag = "odd" if i%2 else "even"
                self.prod_tree.insert("","end",tags=(tag,), values=(
                    row[0], row[1], row[2],
                    f"Rs.{row[3]:,.2f}", row[4]))
            conn.close()
        except Exception: pass

    def _load_payments(self, start, end):
        try:
            conn = sqlite3.connect("pharmacy.db")
            cur  = conn.cursor()
            cur.execute("SELECT SUM(net_amount) FROM sales WHERE DATE(sale_date) BETWEEN ? AND ?",
                        (start, end))
            tot = (cur.fetchone()[0] or 1)
            cur.execute("""
                SELECT payment_method,COUNT(*),SUM(net_amount)
                FROM sales WHERE DATE(sale_date) BETWEEN ? AND ?
                GROUP BY payment_method
            """, (start, end))
            for i, row in enumerate(cur.fetchall()):
                tag = "odd" if i%2 else "even"
                pct = (row[2]/tot*100) if tot else 0
                self.pay_tree.insert("","end",tags=(tag,), values=(
                    row[0], row[1], f"Rs.{row[2]:,.2f}", f"{pct:.1f}%"))
            conn.close()
        except Exception: pass

    # ── Actions ───────────────────────────────────────────────────────────────
    def _view_details(self):
        sel = self.sales_tree.selection()
        if not sel: messagebox.showwarning("Select","Choose a sale first."); return
        sale_id = self.sales_tree.item(sel[0])["values"][0]
        try:
            sale, items = self.sale_manager.get_sale_details(sale_id)
        except Exception as exc:
            messagebox.showerror("Error", str(exc)); return

        win = ctk.CTkToplevel(self)
        win.title(f"Sale Details — {sale[1]}")
        win.geometry("700x500")
        win.configure(fg_color=C_SURFACE)
        win.grab_set()

        page_header(win, f"🧾  {sale[1]}")

        info = ctk.CTkFrame(win, fg_color="transparent")
        info.pack(fill="x", padx=24, pady=12)

        def kv(parent, k, v, bold=False):
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(anchor="w")
            ctk.CTkLabel(r, text=k+"  ", font=BODY(),
                         text_color=C_TEXT_MUTED).pack(side="left")
            ctk.CTkLabel(r, text=v,
                         font=BODY_BOLD() if bold else BODY(),
                         text_color=C_TEXT).pack(side="left")

        col1 = ctk.CTkFrame(info, fg_color="transparent")
        col1.pack(side="left", fill="both", expand=True)
        kv(col1, "Customer:", sale[2])
        kv(col1, "Date:", str(sale[7]))
        kv(col1, "Payment:", sale[6])

        col2 = ctk.CTkFrame(info, fg_color="transparent")
        col2.pack(side="right", fill="both", expand=True)
        kv(col2, "Total:", f"Rs.{sale[4]:,.2f}")
        kv(col2, "Discount:", f"Rs.{sale[5] or 0:,.2f}")
        kv(col2, "Net:", f"Rs.{sale[5]:,.2f}", bold=True)

        ctk.CTkFrame(win, height=1, fg_color=C_BORDER).pack(fill="x", padx=24)

        tf = ctk.CTkFrame(win, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=24, pady=12)
        sn = apply_table_style("Det.Treeview")
        cols = ("Medicine","Batch","Qty","Unit Price","Total")
        it = ttk.Treeview(tf, columns=cols, show="headings", height=8, style=sn)
        for c in cols:
            it.heading(c, text=c)
            it.column(c, width=120, anchor="center")
        for item in items:
            it.insert("","end", values=(item[3],item[4],item[5],
                                        f"Rs.{item[6]:,.2f}",f"Rs.{item[7]:,.2f}"))
        ys = ttk.Scrollbar(tf, orient="vertical", command=it.yview)
        it.configure(yscrollcommand=ys.set)
        it.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")

        secondary_button(win, "Close", command=win.destroy, width=100).pack(pady=12)

    def _print_receipt(self):
        sel = self.sales_tree.selection()
        if not sel: messagebox.showwarning("Select","Choose a sale first."); return
        inv = self.sales_tree.item(sel[0])["values"][1]
        messagebox.showinfo("Print", f"Would print receipt for {inv}")

    def _refund(self):
        sel = self.sales_tree.selection()
        if not sel: messagebox.showwarning("Select","Choose a sale first."); return
        vals     = self.sales_tree.item(sel[0])["values"]
        sale_id  = vals[0]
        inv      = vals[1]
        if not messagebox.askyesno("Refund",
                                   f"Refund and delete sale {inv}?\n"
                                   "Stock will be restored. Cannot be undone."):
            return
        try:
            sale, items = self.sale_manager.get_sale_details(sale_id)
            conn = sqlite3.connect("pharmacy.db")
            cur  = conn.cursor()
            for it in items:
                cur.execute("UPDATE medicines SET quantity=quantity+? WHERE id=? AND batch=?",
                            (it[5], it[2], it[4]))
            cur.execute("DELETE FROM sales WHERE id=?", (sale_id,))
            conn.commit(); conn.close()
            messagebox.showinfo("Refunded",
                                f"Sale {inv} refunded.\nAmount: Rs.{sale[5]:,.2f}")
            self.load_sales()
        except Exception as exc:
            messagebox.showerror("Refund Failed", str(exc))

    def _export(self):
        try:
            from tkinter import filedialog
            import csv
            fn = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV","*.csv")])
            if not fn: return
            with open(fn, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Invoice","Date & Time","Customer","Items",
                             "Subtotal","Discount","Total","Payment"])
                for iid in self.sales_tree.get_children():
                    w.writerow(self.sales_tree.item(iid)["values"][1:])
            messagebox.showinfo("Exported", f"Saved to {fn}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))