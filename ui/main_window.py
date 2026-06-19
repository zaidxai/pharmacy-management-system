# ui/main_window.py
# ─────────────────────────────────────────────────────────────────────────────
# REDESIGN: Clean light-mode POS shell.
#   • Dark sidebar (slate-900) + white main area — classic professional split
#   • NavButton: left indicator, icon, label, smooth hover
#   • Live clock in sidebar footer
#   • All page logic/routing unchanged
# ─────────────────────────────────────────────────────────────────────────────

import customtkinter as ctk
from datetime import datetime
from ui.theme import *

class NavButton(ctk.CTkFrame):
    """Sidebar navigation item with active-state indicator strip."""

    def __init__(self, parent, icon: str, label: str, command, **kwargs):
        super().__init__(parent, fg_color="transparent", corner_radius=8,
                         height=44, **kwargs)
        self.command = command
        self._active = False
        self.pack_propagate(False)

        # Left indicator bar
        self.indicator = ctk.CTkFrame(self, width=3, fg_color="transparent",
                                      corner_radius=99)
        self.indicator.pack(side="left", fill="y", padx=(6, 0), pady=8)

        # Button
        self.btn = ctk.CTkButton(
            self,
            text=f" {icon}   {label}",
            font=ctk.CTkFont(family=FONT, size=12),
            anchor="w",
            fg_color="transparent",
            hover_color="#1e293b",
            text_color="#94a3b8",
            corner_radius=7,
            height=38,
            command=self._click,
        )
        self.btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

    def _click(self):
        self.command()

    def set_active(self, active: bool):
        self._active = active
        if active:
            self.indicator.configure(fg_color="#34d399")          # emerald-400
            self.btn.configure(fg_color="#134e4a",                # teal-900
                               text_color="#ecfdf5",              # emerald-50
                               font=ctk.CTkFont(family=FONT, size=12, weight="bold"))
        else:
            self.indicator.configure(fg_color="transparent")
            self.btn.configure(fg_color="transparent",
                               text_color="#94a3b8",
                               font=ctk.CTkFont(family=FONT, size=12))


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pharmacy Pro  •  Point of Sale")
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(fg_color=C_SIDEBAR)

        from backend.medicine_manager import MedicineManager
        from backend.sale_manager import SaleManager
        self.medicine_manager = MedicineManager()
        self.sale_manager = SaleManager()

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self._build_sidebar()
        self._build_main()
        self._register_pages()
        self.show_page("DashboardPage")

    # ── Sidebar ───────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=232, fg_color=C_SIDEBAR, corner_radius=0)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(1, weight=1)
        self.sidebar = sb

        # ── Logo zone ─────────────────────────────────────────────────────────
        logo = ctk.CTkFrame(sb, fg_color="#020617", corner_radius=0, height=116)
        logo.grid(row=0, column=0, sticky="ew")
        logo.grid_propagate(False)

        ctk.CTkLabel(logo, text="⚕",
                     font=ctk.CTkFont(size=34), text_color="#34d399").pack(pady=(26, 0))
        ctk.CTkLabel(logo, text="Pharmacy Pro",
                     font=ctk.CTkFont(family=FONT, size=14, weight="bold"),
                     text_color="#f8fafc").pack()
        ctk.CTkLabel(logo, text="Point of Sale  v2.0",
                     font=ctk.CTkFont(family=FONT, size=9),
                     text_color="#475569").pack(pady=(2, 0))

        # ── Nav ───────────────────────────────────────────────────────────────
        nav = ctk.CTkFrame(sb, fg_color="transparent")
        nav.grid(row=1, column=0, sticky="nsew", padx=8, pady=10)

        items = [
            ("🏠", "Dashboard",        "DashboardPage"),
            ("🛒", "Make Order",       "OrderPage"),
            ("📈", "Sales History",    "SalesHistoryPage"),
            ("💊", "Medicines",        "MedicinePage"),
            ("📋", "Inventory",        "ViewPage"),
            ("📊", "Reports",          "ReportsPage"),
        ]
        self.nav_btns: dict[str, NavButton] = {}
        for icon, label, name in items:
            btn = NavButton(nav, icon=icon, label=label,
                            command=lambda n=name: self.show_page(n))
            btn.pack(fill="x", pady=1)
            self.nav_btns[name] = btn

        # ── Divider ───────────────────────────────────────────────────────────
        ctk.CTkFrame(sb, height=1, fg_color="#1e293b",
                     corner_radius=0).grid(row=2, column=0, sticky="ew",
                                           padx=16, pady=4)

        # ── Footer ────────────────────────────────────────────────────────────
        foot = ctk.CTkFrame(sb, fg_color="transparent")
        foot.grid(row=3, column=0, sticky="ew", padx=14, pady=12)

        # Clock row
        clk = ctk.CTkFrame(foot, fg_color="transparent")
        clk.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(clk, text="🕐", font=ctk.CTkFont(size=14),
                     text_color="#475569").pack(side="left")
        clk_info = ctk.CTkFrame(clk, fg_color="transparent")
        clk_info.pack(side="left", padx=(10, 0))
        self.time_lbl = ctk.CTkLabel(clk_info, text="",
                                     font=ctk.CTkFont(family=FONT, size=12, weight="bold"),
                                     text_color="#e2e8f0")
        self.time_lbl.pack(anchor="w")
        self.date_lbl = ctk.CTkLabel(clk_info, text="",
                                     font=ctk.CTkFont(family=FONT, size=9),
                                     text_color="#475569")
        self.date_lbl.pack(anchor="w")
        self._tick()

        # User row
        usr = ctk.CTkFrame(foot, fg_color="transparent")
        usr.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(usr, text="👨‍⚕️", font=ctk.CTkFont(size=14),
                     text_color="#475569").pack(side="left")
        ui = ctk.CTkFrame(usr, fg_color="transparent")
        ui.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(ui, text="Pharmacist",
                     font=ctk.CTkFont(family=FONT, size=10, weight="bold"),
                     text_color="#e2e8f0").pack(anchor="w")
        ctk.CTkLabel(ui, text="● Active Session",
                     font=ctk.CTkFont(family=FONT, size=9),
                     text_color="#4ade80").pack(anchor="w")

        ctk.CTkLabel(foot, text="© 2025 Pharmacy Pro",
                     font=ctk.CTkFont(family=FONT, size=8),
                     text_color="#334155").pack(anchor="w")
        ctk.CTkLabel(foot, text="Developed by Zaid Mehmood",
                     font=ctk.CTkFont(family=FONT, size=8, weight="bold"),
                     text_color="#fbbf24").pack(anchor="w", pady=(2, 0))

    # ── Main area ─────────────────────────────────────────────────────────────
    def _build_main(self):
        self.container = ctk.CTkFrame(self, fg_color=C_BG, corner_radius=0)
        self.container.grid(row=0, column=1, sticky="nsew")
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

    # ── Page registration ─────────────────────────────────────────────────────
    def _register_pages(self):
        from ui.medicine_page  import MedicinePage
        from ui.dashboard_page import DashboardPage
        from ui.view_page      import ViewPage
        from ui.reports_page   import ReportsPage
        from ui.order_page     import OrderPage
        from ui.sales_history  import SalesHistoryPage

        self.pages: dict[str, ctk.CTkFrame] = {}
        for P in [DashboardPage, OrderPage, SalesHistoryPage,
                  MedicinePage, ViewPage, ReportsPage]:
            pg = P(self.container, self)
            self.pages[P.__name__] = pg
            pg.grid(row=0, column=0, sticky="nsew")

    # ── Routing ───────────────────────────────────────────────────────────────
    def show_page(self, name: str):
        pg = self.pages[name]
        pg.tkraise()
        for n, b in self.nav_btns.items():
            b.set_active(n == name)

        if name == "DashboardPage"   and hasattr(pg, "refresh_data"):   pg.refresh_data()
        elif name == "SalesHistoryPage" and hasattr(pg, "load_sales"):  pg.load_sales()
        elif name == "ViewPage"         and hasattr(pg, "refresh"):     pg.refresh()
        elif name == "ReportsPage"      and hasattr(pg, "load_all_reports"): pg.load_all_reports()

    # ── Clock ─────────────────────────────────────────────────────────────────
    def _tick(self):
        n = datetime.now()
        self.time_lbl.configure(text=n.strftime("%I:%M:%S %p"))
        self.date_lbl.configure(text=n.strftime("%b %d, %Y"))
        self.after(1000, self._tick)

    def update_time(self): self._tick()  # legacy alias
    def get_medicine_manager(self): return self.medicine_manager
    def get_sale_manager(self):     return self.sale_manager