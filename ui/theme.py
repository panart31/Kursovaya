"""Цвета и стили, чтобы окно выглядело аккуратно."""

from __future__ import annotations

from tkinter import ttk

COLORS = {
    "bg": "#eef2f7",
    "card": "#ffffff",
    "header": "#0f172a",
    "header_muted": "#94a3b8",
    "header_text": "#f8fafc",
    "text": "#0f172a",
    "muted": "#64748b",
    "border": "#d7dee8",
    "accent": "#2563eb",
    "accent_dark": "#1d4ed8",
    "accent_light": "#dbeafe",
    "success": "#15803d",
    "error": "#b91c1c",
    "warning": "#b45309",
    "tape_bg": "#f8fafc",
    "cell": "#ffffff",
    "cell_one": "#dbeafe",
    "cell_border": "#cbd5e1",
    "head": "#dc2626",
}

FONT_UI = ("Segoe UI", 10)
FONT_UI_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI Semibold", 21)
FONT_SUBTITLE = ("Segoe UI", 10)
FONT_CODE = ("Consolas", 11)
FONT_MONO_SMALL = ("Consolas", 9)


def apply_theme(root) -> None:
    """Настраивает ttk-стили один раз при запуске."""
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=COLORS["bg"], foreground=COLORS["text"], font=FONT_UI)
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"])
    style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
    style.configure("Card.TLabel", background=COLORS["card"], foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["card"], foreground=COLORS["muted"], font=FONT_SMALL)

    style.configure(
        "TLabelframe",
        background=COLORS["card"],
        bordercolor=COLORS["border"],
        relief="solid",
        borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label",
        background=COLORS["card"],
        foreground=COLORS["muted"],
        font=FONT_UI_BOLD,
    )

    style.configure(
        "TButton",
        background=COLORS["card"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        focuscolor=COLORS["card"],
        padding=(12, 7),
        font=FONT_UI,
    )
    style.map(
        "TButton",
        background=[("active", "#e8eef8"), ("pressed", "#dbe7fb")],
        bordercolor=[("active", COLORS["accent"])],
    )

    style.configure(
        "Accent.TButton",
        background=COLORS["accent"],
        foreground="#ffffff",
        bordercolor=COLORS["accent"],
        padding=(16, 8),
        font=FONT_UI_BOLD,
    )
    style.map(
        "Accent.TButton",
        background=[("active", COLORS["accent_dark"]), ("pressed", "#1e40af"), ("disabled", "#93b4f5")],
        foreground=[("disabled", "#eef2f7")],
    )

    style.configure(
        "TEntry",
        fieldbackground="#ffffff",
        bordercolor=COLORS["border"],
        lightcolor=COLORS["border"],
        darkcolor=COLORS["border"],
        padding=6,
    )
    style.configure(
        "TCombobox",
        fieldbackground="#ffffff",
        background="#ffffff",
        bordercolor=COLORS["border"],
        arrowcolor=COLORS["muted"],
        padding=4,
    )

    style.configure(
        "Treeview",
        background="#ffffff",
        fieldbackground="#ffffff",
        foreground=COLORS["text"],
        rowheight=24,
        bordercolor=COLORS["border"],
        font=FONT_SMALL,
    )
    style.configure(
        "Treeview.Heading",
        background="#f1f5f9",
        foreground=COLORS["muted"],
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        padding=(6, 4),
    )
    style.map("Treeview", background=[("selected", COLORS["accent_light"])], foreground=[("selected", COLORS["text"])])

    style.configure(
        "TScale",
        background=COLORS["card"],
        troughcolor="#e2e8f0",
        bordercolor=COLORS["card"],
        lightcolor=COLORS["accent"],
        darkcolor=COLORS["accent"],
        sliderlength=18,
        borderwidth=0,
    )
