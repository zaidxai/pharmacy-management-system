# ui/view_page.py
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
from backend.medicine_manager import MedicineManager
import csv
from datetime import datetime
from ui.theme import *


class ViewPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=C_BG, corner_radius=0)
        self.controller = controller
        self.manager = (controller.medicine_manager
                        if hasattr(controller, "medicine_manager")
                        else MedicineManager())
        if hasattr(controller, "sale_manager"):
            self.sale_manager = controller.sale_manager
        self._all = []
        self._filtered = []
        self._build()
        self.load_medicines()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build(self):
        page_header(self, "📋  Inventory",
                    subtitle="Complete medicine stock overview")

        # ── Toolbar ───────────────────────────────────────────────────────────
        toolbar = ctk.CTkFrame(self, fg_color=C_SURFACE,
                               corner_radius=0, height=54)
        toolbar.pack(fill="x")
        ctk.CTkFrame(self, height=1, fg_color=C_BORDER, corner_radius=0).pack(fill="x")

        tl = ctk.CTkFrame(toolbar, fg_color="transparent")
        tl.pack(side="left", fill="y", padx=20, pady=10)

        self.search_e = field_entry(tl, placeholder="🔍  Search…", width=240)
        self.search_e.pack(side="left", padx=(0, 10))
        self.search_e.bind("<KeyRelease>", lambda e: self._apply())

        self.s_type = ctk.CTkComboBox(tl, values=["Name","Batch","All Fields"],
                                      width=110, height=36, fg_color=C_BG,
                                      border_color=C_BORDER, font=BODY())
        self.s_type.set("Name")
        self.s_type.pack(side="left", padx=(0, 10))

        self.stk_f = ctk.CTkComboBox(
            tl, values=["All Stock","Low Stock (<10)","Out of Stock","In Stock"],
            width=140, height=36, fg_color=C_BG, border_color=C_BORDER, font=BODY())
        self.stk_f.set("All Stock")
        self.stk_f.pack(side="left", padx=(0, 10))
        self.stk_f.bind("<<ComboboxSelected>>", lambda e: self._apply())

        self.exp_f = ctk.CTkComboBox(
            tl, values=["All","Expiring Soon (30d)","Expired","Valid"],
            width=155, height=36, fg_color=C_BG, border_color=C_BORDER, font=BODY())
        self.exp_f.set("All")
        self.exp_f.pack(side="left", padx=(0, 10))
        self.exp_f.bind("<<ComboboxSelected>>", lambda e: self._apply())

        secondary_button(tl, "Clear", icon="✕",
                         command=self._clear_f, width=76).pack(side="left")

        tr = ctk.CTkFrame(toolbar, fg_color="transparent")
        tr.pack(side="right", fill="y", padx=20, pady=10)

        primary_button(tr, "Refresh", icon="⟳",
                       command=self.load_medicines, width=96).pack(side="left", padx=(0, 8))
        secondary_button(tr, "Export CSV", icon="📤",
                         command=self._export, width=110).pack(side="left", padx=(0, 8))
        primary_button(tr, "Add Medicine", icon="➕",
                       command=lambda: controller.show_page("MedicinePage"),
                       width=130).pack(side="left")

        # ── Table ─────────────────────────────────────────────────────────────
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=20, pady=16)

        tbl_card = card(main)
        tbl_card.pack(fill="both", expand=True)

        # Stats row inside card
        stats_row = ctk.CTkFrame(tbl_card, fg_color="transparent")
        stats_row.pack(fill="x", padx=16, pady=(10, 4))

        self.stats_lbl = ctk.CTkLabel(stats_row, text="", font=SMALL(),
                                      text_color=C_TEXT_MUTED)
        self.stats_lbl.pack(side="left")

        self.updated_lbl = ctk.CTkLabel(stats_row, text="", font=SMALL(),
                                         text_color=C_TEXT_MUTED)
        self.updated_lbl.pack(side="right")

        # Treeview
        tf = ctk.CTkFrame(tbl_card, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        sname = apply_table_style("Inv.Treeview")
        cols  = ("Name","Batch","Quantity","Price","Expiry","Status")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                 height=20, style=sname)

        cfg = [("Name",200,"Medicine Name"), ("Batch",120,"Batch No."),
               ("Quantity",80,"Qty"), ("Price",100,"Price (Rs.)"),
               ("Expiry",110,"Expiry Date"), ("Status",110,"Status")]
        for col, width, heading in cfg:
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center", minwidth=70)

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
        self.tree.bind("<Double-1>", self._detail)

    # ── Data ──────────────────────────────────────────────────────────────────
    def load_medicines(self, data=None):
        self._all = self.manager.get_all_medicines()
        self._filtered = []
        self._render(data if data else self._all)
        self.updated_lbl.configure(
            text=f"Updated: {datetime.now():%I:%M:%S %p}")

    def _render(self, meds):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for i, m in enumerate(meds):
            qty = int(m.quantity)
            if qty == 0:
                status = "❌ Out of Stock"; tag = "out"
            elif qty < 5:
                status = "⚠️ Critical";     tag = "out"
            elif qty < 10:
                status = "⚠️ Low Stock";    tag = "low"
            else:
                status = "✅ In Stock";     tag = ("odd" if i%2 else "even")
            try:
                if 0 <= (datetime.strptime(m.expiry,"%Y-%m-%d")-datetime.now()).days <= 30:
                    tag = "expiring"
                    status += " ⏳"
            except Exception: pass
            self.tree.insert("", "end", tags=(tag,),
                             values=(m.name, m.batch, m.quantity,
                                     f"Rs.{float(m.price):.2f}",
                                     m.expiry, status))
        total = len(self._all)
        low   = sum(1 for m in self._all if 0 < int(m.quantity) < 10)
        out   = sum(1 for m in self._all if int(m.quantity) == 0)
        self.stats_lbl.configure(
            text=f"{total} medicines  •  ⚠️ Low: {low}  •  ❌ Out: {out}  •  Showing: {len(meds)}")

    def _apply(self, event=None):
        q     = self.search_e.get().strip().lower()
        stype = self.s_type.get()
        stkf  = self.stk_f.get()
        expf  = self.exp_f.get()
        data  = self._all.copy()

        if q:
            if stype == "Name":
                data = [m for m in data if q in m.name.lower()]
            elif stype == "Batch":
                data = [m for m in data if q in m.batch.lower()]
            else:
                data = [m for m in data if any(q in str(x).lower()
                        for x in (m.name,m.batch,m.quantity,m.price,m.expiry))]

        if stkf == "Low Stock (<10)":
            data = [m for m in data if 0 < int(m.quantity) < 10]
        elif stkf == "Out of Stock":
            data = [m for m in data if int(m.quantity) == 0]
        elif stkf == "In Stock":
            data = [m for m in data if int(m.quantity) > 0]

        if expf == "Expiring Soon (30d)":
            data = [m for m in data if self._exp_soon(m.expiry)]
        elif expf == "Expired":
            data = [m for m in data if self._expired(m.expiry)]
        elif expf == "Valid":
            data = [m for m in data if not self._expired(m.expiry)]

        self._filtered = data
        self._render(data)

    @staticmethod
    def _exp_soon(s, days=30):
        try: return 0 <= (datetime.strptime(s,"%Y-%m-%d")-datetime.now()).days <= days
        except: return False

    @staticmethod
    def _expired(s):
        try: return datetime.strptime(s,"%Y-%m-%d") < datetime.now()
        except: return False

    def _clear_f(self):
        self.search_e.delete(0,"end")
        self.s_type.set("Name"); self.stk_f.set("All Stock"); self.exp_f.set("All")
        self._render(self._all)

    def _detail(self, event):
        sel = self.tree.selection()
        if not sel: return
        v = self.tree.item(sel[0], "values")
        messagebox.showinfo("Medicine Details",
                            f"Name     : {v[0]}\n"
                            f"Batch    : {v[1]}\n"
                            f"Quantity : {v[2]}\n"
                            f"Price    : {v[3]}\n"
                            f"Expiry   : {v[4]}\n"
                            f"Status   : {v[5]}")

    def _export(self):
        try:
            fn = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV","*.csv")])
            if not fn: return
            data = self._filtered if self._filtered else self._all
            with open(fn,"w",newline="",encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["Name","Batch","Qty","Price","Expiry","Status","Exported"])
                for m in data:
                    qty = int(m.quantity)
                    status = ("Out of Stock" if qty==0
                              else ("Low Stock" if qty<10 else "In Stock"))
                    w.writerow([m.name,m.batch,m.quantity,
                                f"{float(m.price):.2f}",m.expiry,status,
                                datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
            messagebox.showinfo("Exported",
                                f"Saved: {fn}\nRecords: {len(data)}")
        except PermissionError:
            messagebox.showerror("Error","Close the file in Excel first.")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))

    def refresh(self):
        self.load_medicines()