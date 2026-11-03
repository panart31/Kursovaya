"""Цвета, шрифты и мелкие помощники для отрисовки.

Палитра вынесена отдельно, чтобы можно было переключать тёмную и светлую
тему одним вызовом set_theme(). Виджеты запоминают цвета при создании,
поэтому после смены темы окно собирается заново.
"""

from __future__ import annotations

from tkinter import ttk

DARK = {
    "bg": "#0a0f1c",
    "surface": "#131a2b",
    "surface_alt": "#1a2337",
    "elevated": "#22304d",
    "border": "#263149",
    "border_soft": "#1c2538",
    "text": "#e8eefc",
    "muted": "#8394b5",
    "accent": "#4f8cff",
    "accent_hover": "#6ea3ff",
    "accent_press": "#3b76e0",
    "accent_soft": "#1b2c4d",
    "on_accent": "#ffffff",
    "success": "#34d399",
    "warning": "#fbbf24",
    "error": "#fb7185",
    "error_soft": "#3a1a26",
    "cell": "#182136",
    "cell_one": "#25406e",
    "cell_one_text": "#d3e2ff",
    "cell_text": "#54627e",
    "cell_border": "#2a3550",
    "head": "#4f8cff",
    "stripe": "#161f33",
    "editor_bg": "#0d1424",
    "close_hover": "#e5484d",
}

LIGHT = {
    "bg": "#eef2f9",
    "surface": "#ffffff",
    "surface_alt": "#f5f8fd",
    "elevated": "#e7eefb",
    "border": "#dbe3ef",
    "border_soft": "#e8eef8",
    "text": "#0f172a",
    "muted": "#64748b",
    "accent": "#2563eb",
    "accent_hover": "#3b82f6",
    "accent_press": "#1d4ed8",
    "accent_soft": "#e0ecff",
    "on_accent": "#ffffff",
    "success": "#15803d",
    "warning": "#b45309",
    "error": "#dc2626",
    "error_soft": "#fee2e2",
    "cell": "#ffffff",
    "cell_one": "#dbeafe",
    "cell_one_text": "#1d4ed8",
    "cell_text": "#94a3b8",
    "cell_border": "#cfdae9",
    "head": "#2563eb",
    "stripe": "#f6f8fc",
    "editor_bg": "#ffffff",
    "close_hover": "#e5484d",
}

PALETTES = {"dark": DARK, "light": LIGHT}
CURRENT = "dark"
COLORS = dict(DARK)

FONT_UI = ("Segoe UI", 11)
FONT_UI_BOLD = ("Segoe UI", 11, "bold")
FONT_SMALL = ("Segoe UI", 10)
FONT_TINY = ("Segoe UI", 9)
FONT_SECTION = ("Segoe UI", 9, "bold")
FONT_TITLE = ("Segoe UI Semibold", 20)
FONT_SUBTITLE = ("Segoe UI", 10)
FONT_STAT = ("Segoe UI Semibold", 19)
FONT_CODE = ("Consolas", 12)
FONT_MONO = ("Consolas", 10)
FONT_CELL = ("Consolas", 21, "bold")
FONT_BUTTON = ("Segoe UI Semibold", 11)


def set_theme(name: str) -> str:
    """Делает палитру активной и возвращает её название."""
    global CURRENT
    if name not in PALETTES:
        name = "dark"
    CURRENT = name
    COLORS.clear()
    COLORS.update(PALETTES[name])
    return name


def toggle_theme() -> str:
    """Переключает тему на противоположную."""
    return set_theme("light" if CURRENT == "dark" else "dark")


def _rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def mix(first: str, second: str, amount: float) -> str:
    """Смешивает два цвета: amount=0 даёт first, amount=1 даёт second."""
    if amount <= 0:
        return first
    if amount >= 1:
        return second
    r1, g1, b1 = _rgb(first)
    r2, g2, b2 = _rgb(second)
    return "#%02x%02x%02x" % (
        int(r1 + (r2 - r1) * amount),
        int(g1 + (g2 - g1) * amount),
        int(b1 + (b2 - b1) * amount),
    )


def rounded_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    """Рисует прямоугольник со скруглёнными углами через сглаженный полигон."""
    radius = max(0.0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = (
        x1 + radius, y1, x2 - radius, y1, x2, y1,
        x2, y1 + radius, x2, y2 - radius, x2, y2,
        x2 - radius, y2, x1 + radius, y2, x1, y2,
        x1, y2 - radius, x1, y1 + radius, x1, y1,
    )
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


def apply_theme(root) -> None:
    """Настраивает стили стандартных ttk-виджетов под текущую палитру."""
    c = COLORS
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=c["bg"], foreground=c["text"], font=FONT_UI)
    style.configure("TFrame", background=c["bg"])
    style.configure("TLabel", background=c["bg"], foreground=c["text"])

    style.configure(
        "TCombobox",
        fieldbackground=c["surface_alt"],
        background=c["surface_alt"],
        foreground=c["text"],
        bordercolor=c["border"],
        arrowcolor=c["muted"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        padding=6,
        relief="flat",
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", c["surface_alt"])],
        foreground=[("readonly", c["text"])],
        bordercolor=[("focus", c["accent"])],
    )

    style.configure(
        "TEntry",
        fieldbackground=c["cell"],
        foreground=c["text"],
        insertcolor=c["text"],
        bordercolor=c["border"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        padding=7,
        relief="flat",
    )
    style.map("TEntry", bordercolor=[("focus", c["accent"])])

    style.configure(
        "Treeview",
        background=c["surface"],
        fieldbackground=c["surface"],
        foreground=c["text"],
        rowheight=31,
        borderwidth=0,
        relief="flat",
        font=FONT_SMALL,
    )
    style.configure(
        "Treeview.Heading",
        background=c["surface"],
        foreground=c["muted"],
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        borderwidth=0,
        padding=(10, 8),
    )
    style.map(
        "Treeview.Heading",
        background=[("active", c["surface_alt"])],
    )
    style.map(
        "Treeview",
        background=[("selected", c["accent_soft"])],
        foreground=[("selected", c["text"])],
    )
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    style.configure(
        "Vertical.TScrollbar",
        background=c["surface_alt"],
        troughcolor=c["bg"],
        bordercolor=c["bg"],
        arrowcolor=c["muted"],
        lightcolor=c["surface_alt"],
        darkcolor=c["surface_alt"],
        relief="flat",
        width=12,
        arrowsize=0,
    )
    style.map("Vertical.TScrollbar", background=[("active", c["border"])])

    root.option_add("*TCombobox*Listbox.background", c["surface_alt"])
    root.option_add("*TCombobox*Listbox.foreground", c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", c["on_accent"])
