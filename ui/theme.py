# ui/theme.py
# ─────────────────────────────────────────────────────────────────────────────
# Shared design tokens, reusable components, and animation helpers.
# Import this everywhere so the whole app stays visually consistent.
# ─────────────────────────────────────────────────────────────────────────────

import customtkinter as ctk
from tkinter import ttk

# ── Appearance ────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

# ── Palette ───────────────────────────────────────────────────────────────────
# Primaries
C_PRIMARY       = "#059669"   # emerald-600
C_PRIMARY_DARK  = "#047857"   # emerald-700
C_PRIMARY_LIGHT = "#d1fae5"   # emerald-100
C_PRIMARY_XL    = "#ecfdf5"   # emerald-50

# Neutrals
C_BG            = "#f8fafc"   # slate-50  (page background)
C_SURFACE       = "#ffffff"   # pure white cards
C_BORDER        = "#e2e8f0"   # slate-200
C_BORDER_FOCUS  = "#94a3b8"   # slate-400
C_SIDEBAR       = "#0f172a"   # slate-900 (sidebar stays dark for contrast)
C_SIDEBAR_HOVER = "#1e293b"   # slate-800
C_SIDEBAR_ACTIVE= "#134e4a"   # teal-900

# Text
C_TEXT          = "#0f172a"   # slate-900
C_TEXT_SECONDARY= "#475569"   # slate-600
C_TEXT_MUTED    = "#94a3b8"   # slate-400
C_TEXT_WHITE    = "#f8fafc"

# Semantic
C_RED           = "#ef4444"
C_RED_LIGHT     = "#fee2e2"
C_AMBER         = "#f59e0b"
C_AMBER_LIGHT   = "#fef3c7"
C_BLUE          = "#3b82f6"
C_BLUE_LIGHT    = "#dbeafe"
C_GREEN         = "#10b981"
C_GREEN_LIGHT   = "#d1fae5"
C_PURPLE        = "#8b5cf6"
C_PURPLE_LIGHT  = "#ede9fe"

# ── Typography ────────────────────────────────────────────────────────────────
FONT            = "Segoe UI"

def H1(): return ctk.CTkFont(family=FONT, size=22, weight="bold")
def H2(): return ctk.CTkFont(family=FONT, size=16, weight="bold")
def H3(): return ctk.CTkFont(family=FONT, size=13, weight="bold")
def BODY(): return ctk.CTkFont(family=FONT, size=11)
def BODY_BOLD(): return ctk.CTkFont(family=FONT, size=11, weight="bold")
def SMALL(): return ctk.CTkFont(family=FONT, size=9)
def MONO(): return ctk.CTkFont(family="Consolas", size=10)

# ── Table style (dark headers, light rows, striped) ───────────────────────────
def apply_table_style(style_name: str = "Ph.Treeview"):
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(style_name,
                    background=C_SURFACE,
                    foreground=C_TEXT,
                    rowheight=32,
                    fieldbackground=C_SURFACE,
                    borderwidth=0,
                    font=(FONT, 10))
    style.configure(f"{style_name}.Heading",
                    background=C_BG,
                    foreground=C_TEXT_SECONDARY,
                    relief="flat",
                    font=(FONT, 10, "bold"),
                    padding=(8, 6))
    style.map(style_name,
              background=[("selected", C_PRIMARY)],
              foreground=[("selected", "white")])
    return style_name


def apply_notebook_style():
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Ph.TNotebook",
                    background=C_BG,
                    borderwidth=0,
                    tabmargins=[0, 0, 0, 0])
    style.configure("Ph.TNotebook.Tab",
                    background=C_SURFACE,
                    foreground=C_TEXT_SECONDARY,
                    padding=[14, 8],
                    font=(FONT, 10),
                    borderwidth=0)
    style.map("Ph.TNotebook.Tab",
              background=[("selected", C_SURFACE)],
              foreground=[("selected", C_PRIMARY)],
              font=[("selected", (FONT, 10, "bold"))])


# ── Reusable widget factories ─────────────────────────────────────────────────

def page_header(parent, title: str, subtitle: str = "") -> ctk.CTkFrame:
    """White top bar with title + optional subtitle."""
    bar = ctk.CTkFrame(parent, fg_color=C_SURFACE, corner_radius=0, height=64,
                       border_width=0)
    bar.pack(fill="x")
    bar.pack_propagate(False)

    inner = ctk.CTkFrame(bar, fg_color="transparent")
    inner.pack(side="left", fill="y", padx=24)

    ctk.CTkLabel(inner, text=title, font=H2(),
                 text_color=C_TEXT).pack(anchor="w", pady=(14 if not subtitle else 10, 0))
    if subtitle:
        ctk.CTkLabel(inner, text=subtitle, font=SMALL(),
                     text_color=C_TEXT_MUTED).pack(anchor="w")

    # Bottom border line
    ctk.CTkFrame(parent, height=1, fg_color=C_BORDER, corner_radius=0).pack(fill="x")
    return bar


def card(parent, **kwargs) -> ctk.CTkFrame:
    """Standard white card with border."""
    defaults = dict(fg_color=C_SURFACE, corner_radius=10,
                    border_width=1, border_color=C_BORDER)
    defaults.update(kwargs)
    return ctk.CTkFrame(parent, **defaults)


def section_label(parent, text: str):
    ctk.CTkLabel(parent, text=text, font=H3(), text_color=C_TEXT).pack(
        anchor="w", padx=16, pady=(14, 8))
    ctk.CTkFrame(parent, height=1, fg_color=C_BORDER).pack(fill="x", padx=16, pady=(0, 10))


def primary_button(parent, text, command=None, icon="", width=140, **kwargs):
    defaults = dict(text=f"{icon}  {text}" if icon else text,
                    fg_color=C_PRIMARY, hover_color=C_PRIMARY_DARK,
                    text_color="white", corner_radius=8,
                    font=BODY_BOLD(), height=36, width=width,
                    command=command)
    defaults.update(kwargs)
    return ctk.CTkButton(parent, **defaults)


def secondary_button(parent, text, command=None, icon="", width=120, **kwargs):
    defaults = dict(text=f"{icon}  {text}" if icon else text,
                    fg_color=C_SURFACE, hover_color=C_BG,
                    text_color=C_TEXT_SECONDARY,
                    border_color=C_BORDER, border_width=1,
                    corner_radius=8, font=BODY(), height=36, width=width,
                    command=command)
    defaults.update(kwargs)
    return ctk.CTkButton(parent, **defaults)


def danger_button(parent, text, command=None, width=120, **kwargs):
    defaults = dict(text=text, fg_color="#fef2f2", hover_color=C_RED_LIGHT,
                    text_color=C_RED, border_color="#fecaca", border_width=1,
                    corner_radius=8, font=BODY_BOLD(), height=36, width=width,
                    command=command)
    defaults.update(kwargs)
    return ctk.CTkButton(parent, **defaults)


def field_entry(parent, placeholder="", width=220, **kwargs):
    defaults = dict(placeholder_text=placeholder,
                    fg_color=C_BG, border_color=C_BORDER,
                    border_width=1, corner_radius=7,
                    font=BODY(), height=36,
                    text_color=C_TEXT,
                    placeholder_text_color=C_TEXT_MUTED,
                    width=width)
    defaults.update(kwargs)
    return ctk.CTkEntry(parent, **defaults)


def field_label(parent, text: str):
    return ctk.CTkLabel(parent, text=text, font=BODY_BOLD(),
                        text_color=C_TEXT_SECONDARY)


def badge(parent, text: str, color: str, bg: str) -> ctk.CTkLabel:
    """Pill-shaped status badge."""
    lbl = ctk.CTkLabel(parent, text=f"  {text}  ",
                       font=ctk.CTkFont(family=FONT, size=9, weight="bold"),
                       text_color=color, fg_color=bg, corner_radius=20)
    return lbl


# ── Fade-in animation helper ──────────────────────────────────────────────────
def fade_in(widget, steps=8, delay=18):
    """Staggered alpha-like reveal by packing children one by one."""
    children = widget.winfo_children()
    def _show(i=0):
        if i < len(children):
            try:
                children[i].pack_configure()  # already packed, just ensure visible
            except Exception:
                pass
            widget.after(delay, lambda: _show(i + 1))
    _show()


# ── KPI card ──────────────────────────────────────────────────────────────────
class KPICard(ctk.CTkFrame):
    """
    Compact key-performance-indicator card used on Dashboard and SalesHistory.
    Left-edge coloured strip, icon badge, title, and large value.
    """
    def __init__(self, parent, icon: str, title: str, accent: str, bg_accent: str, **kwargs):
        super().__init__(parent, fg_color=C_SURFACE, corner_radius=10,
                         border_width=1, border_color=C_BORDER, **kwargs)

        # Coloured left strip
        ctk.CTkFrame(self, width=4, fg_color=accent,
                     corner_radius=0).pack(side="left", fill="y")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=14, pady=12)

        # Icon pill
        pill = ctk.CTkFrame(body, fg_color=bg_accent, corner_radius=8,
                            width=32, height=32)
        pill.pack(anchor="w")
        pill.pack_propagate(False)
        ctk.CTkLabel(pill, text=icon, font=ctk.CTkFont(size=15),
                     text_color=accent).pack(expand=True)

        ctk.CTkLabel(body, text=title, font=SMALL(),
                     text_color=C_TEXT_SECONDARY).pack(anchor="w", pady=(6, 0))

        self.value_lbl = ctk.CTkLabel(body, text="—",
                                      font=ctk.CTkFont(family=FONT, size=22, weight="bold"),
                                      text_color=accent)
        self.value_lbl.pack(anchor="w")

    def update(self, value: str):
        self.value_lbl.configure(text=value)