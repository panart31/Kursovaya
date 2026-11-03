"""Своя рамка окна вместо стандартной полосы Windows.

Стандартный заголовок окна выглядит одинаково во всех программах и портит
внешний вид, поэтому окно делается без рамки, а заголовок рисуется сам.
Чтобы при этом не потерять привычные возможности, здесь же реализованы
перетаскивание, кнопки свернуть/развернуть/закрыть и изменение размера
за края окна.
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk

from .theme import COLORS
from .widgets import Button

IS_WINDOWS = sys.platform == "win32"

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SPI_GETWORKAREA = 0x0030

RESIZE_BORDER = 6


def enable_dpi_awareness() -> None:
    """Просит Windows не растягивать окно, чтобы текст был чётким."""
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _hwnd(window: tk.Tk) -> int:
    return ctypes.windll.user32.GetParent(window.winfo_id())


def show_in_taskbar(window: tk.Tk) -> None:
    """Возвращает окну без рамки кнопку на панели задач."""
    if not IS_WINDOWS:
        return
    try:
        user32 = ctypes.windll.user32
        handle = _hwnd(window)
        style = user32.GetWindowLongW(handle, GWL_EXSTYLE)
        style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
        user32.SetWindowLongW(handle, GWL_EXSTYLE, style)
    except Exception:
        pass


def work_area() -> tuple[int, int, int, int] | None:
    """Рабочая область экрана без панели задач."""
    if not IS_WINDOWS:
        return None

    class Rect(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    rect = Rect()
    if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
    return None


class WindowButton(tk.Canvas):
    """Кнопка управления окном: свернуть, развернуть, закрыть."""

    def __init__(self, master, kind: str, command, bg: str, width: int = 46, height: int = 34):
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._kind = kind
        self._command = command
        self._bg = bg
        self._hovering = False
        self._hover_color = COLORS["close_hover"] if kind == "close" else COLORS["surface_alt"]

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", lambda _e: command())
        self._draw()

    def _on_enter(self, _event=None) -> None:
        self._hovering = True
        self._draw()

    def _on_leave(self, _event=None) -> None:
        self._hovering = False
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = int(self["width"])
        height = int(self["height"])
        fill = self._hover_color if self._hovering else self._bg
        self.create_rectangle(0, 0, width, height, fill=fill, outline="")

        icon = "#ffffff" if self._hovering and self._kind == "close" else COLORS["muted"]
        cx, cy = width / 2, height / 2

        if self._kind == "min":
            self.create_line(cx - 6, cy + 4, cx + 6, cy + 4, fill=icon, width=1.4)
        elif self._kind == "max":
            self.create_rectangle(cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5, outline=icon, width=1.3)
        elif self._kind == "restore":
            self.create_rectangle(cx - 6.5, cy - 4, cx + 3.5, cy + 6, outline=icon, width=1.2)
            self.create_line(cx - 3.5, cy - 6.5, cx + 6.5, cy - 6.5, fill=icon, width=1.2)
            self.create_line(cx + 6.5, cy - 6.5, cx + 6.5, cy + 3.5, fill=icon, width=1.2)
        else:
            self.create_line(cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5, fill=icon, width=1.5)
            self.create_line(cx - 5.5, cy + 5.5, cx + 5.5, cy - 5.5, fill=icon, width=1.5)

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self._draw()


class TitleBar(tk.Frame):
    """Полоса заголовка: название, кнопки программы и кнопки окна."""

    HEIGHT = 58

    def __init__(self, master, window: tk.Tk, title: str, subtitle: str):
        super().__init__(master, bg=COLORS["bg"], height=self.HEIGHT)
        self.pack_propagate(False)
        self._window = window
        self._offset = (0, 0)

        self.columnconfigure(1, weight=1)
        self.grid_propagate(False)

        logo = tk.Canvas(self, width=62, height=40, bg=COLORS["bg"], highlightthickness=0, bd=0)
        logo.grid(row=0, column=0, padx=(20, 0), pady=(9, 9))

        titles = tk.Frame(self, bg=COLORS["bg"])
        titles.grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.title_label = tk.Label(
            titles,
            text=title,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 13),
            anchor="w",
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.subtitle_label = tk.Label(
            titles,
            text=subtitle,
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.subtitle_label.grid(row=1, column=0, sticky="w")

        self.logo = logo

        controls = tk.Frame(self, bg=COLORS["bg"])
        controls.grid(row=0, column=2, sticky="e", padx=(0, 6))

        self._buttons = tk.Frame(controls, bg=COLORS["bg"])
        self._buttons.grid(row=0, column=0, padx=(0, 10))

        # порядок как в Windows: свернуть, развернуть, закрыть
        self.min_button = WindowButton(controls, "min", window.minimize, COLORS["bg"])
        self.min_button.grid(row=0, column=3, padx=2)

        self.max_button = WindowButton(controls, "max", window.toggle_maximize, COLORS["bg"])
        self.max_button.grid(row=0, column=4, padx=2)

        self.close_button = WindowButton(controls, "close", window.close, COLORS["bg"])
        self.close_button.grid(row=0, column=5, padx=(2, 0))

        # тянем окно за свободные места заголовка
        for widget in (self, titles, self.title_label, self.subtitle_label, logo):
            widget.bind("<ButtonPress-1>", self._start_move)
            widget.bind("<B1-Motion>", self._do_move)
            widget.bind("<Double-Button-1>", lambda _e: window.toggle_maximize())

        tk.Frame(self, height=1, bg=COLORS["border"]).grid(row=1, column=0, columnspan=3, sticky="ew")
        self.rowconfigure(1, weight=0)

    def add_button(self, text: str, command, variant: str = "ghost") -> Button:
        """Добавляет кнопку программы рядом с кнопками окна."""
        button = Button(self._buttons, text=text, variant=variant, height=34, padx=14, command=command)
        button.grid(row=0, column=self._buttons.grid_size()[0], padx=2)
        return button

    # ------------------------------------------------------------- окно

    def _start_move(self, event) -> None:
        if self._window.is_maximized:
            return
        self._offset = (
            event.x_root - self._window.winfo_x(),
            event.y_root - self._window.winfo_y(),
        )

    def _do_move(self, event) -> None:
        if self._window.is_maximized:
            return
        x = event.x_root - self._offset[0]
        y = event.y_root - self._offset[1]
        self._window.geometry(f"+{x}+{y}")


class WindowResizer:
    """Невидимые полоски по краям окна, за которые его можно растянуть."""

    def __init__(self, window: tk.Tk, min_width: int = 1080, min_height: int = 700):
        self.window = window
        self.min_width = min_width
        self.min_height = min_height
        self._side = ""
        self._start = None
        self._handles: list[tk.Frame] = []
        self._build()

    def _cursor_for(self, side: str) -> str:
        if side in ("n", "s"):
            return "sb_v_double_arrow"
        if side in ("e", "w"):
            return "sb_h_double_arrow"
        if side in ("ne", "sw"):
            return "size_ne_sw"
        return "size_nw_se"

    def _build(self) -> None:
        edges = {
            "n": dict(relx=0, rely=0, relwidth=1, height=RESIZE_BORDER, anchor="nw"),
            "s": dict(relx=0, rely=1, relwidth=1, height=RESIZE_BORDER, anchor="sw"),
            "w": dict(relx=0, rely=0, relheight=1, width=RESIZE_BORDER, anchor="nw"),
            "e": dict(relx=1, rely=0, relheight=1, width=RESIZE_BORDER, anchor="ne"),
        }
        corners = {
            "nw": dict(relx=0, rely=0, anchor="nw"),
            "ne": dict(relx=1, rely=0, anchor="ne"),
            "sw": dict(relx=0, rely=1, anchor="sw"),
            "se": dict(relx=1, rely=1, anchor="se"),
        }

        for side, options in edges.items():
            self._add(side, options)
        for side, options in corners.items():
            options = dict(options, width=RESIZE_BORDER * 2, height=RESIZE_BORDER * 2)
            self._add(side, options)

    def _add(self, side: str, options: dict) -> None:
        handle = tk.Frame(self.window, cursor=self._cursor_for(side), bg=COLORS["bg"])
        handle.place(**options)
        handle.bind("<ButtonPress-1>", lambda event, s=side: self._press(event, s))
        handle.bind("<B1-Motion>", lambda event, s=side: self._drag(event, s))
        handle.bind("<ButtonRelease-1>", lambda _event: self._release())
        self._handles.append(handle)

    def lift(self) -> None:
        for handle in self._handles:
            handle.lift()

    def _press(self, event, side: str) -> None:
        if self.window.is_maximized:
            return
        self._side = side
        self._start = (
            event.x_root,
            event.y_root,
            self.window.winfo_x(),
            self.window.winfo_y(),
            self.window.winfo_width(),
            self.window.winfo_height(),
        )

    def _drag(self, event, side: str) -> None:
        if self._start is None or self.window.is_maximized:
            return
        start_x, start_y, x, y, width, height = self._start
        dx = event.x_root - start_x
        dy = event.y_root - start_y

        if "e" in side:
            width = max(self.min_width, width + dx)
        if "s" in side:
            height = max(self.min_height, height + dy)
        if "w" in side:
            width = max(self.min_width, width - dx)
            x = self._start[2] + (self._start[4] - width)
        if "n" in side:
            height = max(self.min_height, height - dy)
            y = self._start[3] + (self._start[5] - height)

        self.window.geometry(f"{width}x{height}+{x}+{y}")

    def _release(self) -> None:
        self._start = None
        self._side = ""
