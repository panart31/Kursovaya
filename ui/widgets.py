"""Кнопки, ползунок и карточки, нарисованные вручную на Canvas.

Стандартные ttk-кнопки выглядят одинаково во всех программах, поэтому
основные элементы управления здесь рисуются сами: так можно задать
скругления, свои цвета и плавную реакцию на наведение.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from .theme import (
    COLORS,
    FONT_SECTION,
    FONT_SMALL,
    FONT_STAT,
    FONT_TINY,
    mix,
    rounded_rect,
)

FRAME_MS = 16


def surface_of(master) -> str:
    """Подбирает фон под родителем, чтобы не было видно прямоугольника."""
    try:
        return master.cget("bg")
    except tk.TclError:
        return COLORS["surface"]


class Button(tk.Canvas):
    """Кнопка со скруглёнными углами и плавной подсветкой при наведении."""

    STYLES = {
        "primary": {
            "fill": "accent",
            "hover": "accent_hover",
            "press": "accent_press",
            "text": "on_accent",
            "border": None,
        },
        "secondary": {
            "fill": "surface_alt",
            "hover": "elevated",
            "press": "border",
            "text": "text",
            "border": "border",
        },
        "ghost": {
            "fill": None,
            "hover": "surface_alt",
            "press": "border",
            "text": "muted",
            "border": None,
        },
    }

    def __init__(
        self,
        master,
        text: str = "",
        command=None,
        variant: str = "secondary",
        height: int = 38,
        radius: int = 10,
        font=None,
        padx: int = 18,
        **kwargs,
    ):
        super().__init__(
            master,
            height=height,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            bg=surface_of(master),
            **kwargs,
        )
        self._text = text
        self._command = command
        self._variant = variant if variant in self.STYLES else "secondary"
        self._radius = radius
        self._font = font or tkfont.Font(family="Segoe UI Semibold", size=10)
        self._padx = padx
        self._hover = 0.0
        self._hovering = False
        self._pressed = False
        self._timer = None

        natural = tkfont.Font(font=self._font).measure(text) + padx * 2
        self.configure(width=natural)

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    # ---------------------------------------------------------------- вид

    def _palette(self) -> dict:
        style = self.STYLES[self._variant]
        pressed = self._pressed
        base_key = style["press"] if pressed else style["fill"]
        hover_key = style["press"] if pressed else style["hover"]
        fill = COLORS[base_key] if base_key else COLORS["surface"]
        hover = COLORS[hover_key]
        return {
            "fill": mix(fill, hover, self._hover),
            "text": COLORS[style["text"]],
            "border": COLORS[style["border"]] if style["border"] else None,
        }

    def _draw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 4)
        height = max(self.winfo_height(), 4)
        palette = self._palette()

        if self._variant == "ghost" and self._hover < 0.02:
            fill, outline = self["bg"], ""
        else:
            fill = palette["fill"]
            outline = palette["border"] or fill

        rounded_rect(
            self,
            0.5,
            0.5,
            width - 0.5,
            height - 0.5,
            self._radius,
            fill=fill,
            outline=outline,
            width=1,
        )
        self.create_text(
            width / 2,
            height / 2,
            text=self._text,
            fill=palette["text"],
            font=self._font,
        )

    # ------------------------------------------------------------ события

    def _on_enter(self, _event=None) -> None:
        self._hovering = True
        self._start()

    def _on_leave(self, _event=None) -> None:
        self._hovering = False
        self._pressed = False
        self._start()

    def _on_press(self, _event=None) -> None:
        self._pressed = True
        self._draw()

    def _on_release(self, event=None) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self._draw()
        inside = True
        if event is not None:
            inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        if was_pressed and inside and self._command is not None:
            self._command()

    def _start(self) -> None:
        if self._timer is None:
            self._step()

    def _step(self) -> None:
        target = 1.0 if self._hovering else 0.0
        self._hover += (target - self._hover) * 0.32
        if abs(target - self._hover) < 0.02:
            self._hover = target
            self._timer = None
        else:
            self._timer = self.after(FRAME_MS, self._step)
        self._draw()

    # ----------------------------------------------------------- свойства

    def configure(self, **kwargs):
        """Поддерживает привычный configure(text=...)."""
        text = kwargs.pop("text", None)
        if text is not None:
            self._text = text
            self._draw()
        if kwargs:
            super().configure(**kwargs)

    def set_text(self, text: str) -> None:
        self.configure(text=text)


class Slider(tk.Canvas):
    """Горизонтальный ползунок с плавной заливкой дорожки."""

    def __init__(
        self,
        master,
        from_: int = 1,
        to: int = 10,
        value: int = 8,
        width: int = 190,
        command=None,
        **kwargs,
    ):
        super().__init__(
            master,
            height=30,
            width=width,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            bg=surface_of(master),
            **kwargs,
        )
        self._from = from_
        self._to = max(to, from_ + 1)
        self._value = float(value)
        self._command = command
        self._dragging = False

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    def get(self) -> int:
        return int(round(self._value))

    def set(self, value: int) -> None:
        self._value = max(self._from, min(self._to, float(value)))
        self._draw()

    def _fraction(self) -> float:
        return (self._value - self._from) / (self._to - self._from)

    def _draw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 20)
        height = max(self.winfo_height(), 10)
        radius = 4
        top = height / 2 - radius
        bottom = height / 2 + radius
        left, right = 9, width - 9

        rounded_rect(self, left, top, right, bottom, radius, fill=COLORS["elevated"], outline="")

        fraction = self._fraction()
        knob_x = left + (right - left) * fraction
        if knob_x > left + 2:
            rounded_rect(self, left, top, knob_x, bottom, radius, fill=COLORS["accent"], outline="")

        self.create_oval(
            knob_x - 8,
            height / 2 - 8,
            knob_x + 8,
            height / 2 + 8,
            fill=COLORS["surface"],
            outline=COLORS["accent"],
            width=2,
        )

    def _pick(self, x: int) -> float:
        width = max(self.winfo_width(), 20)
        left, right = 9, width - 9
        fraction = (x - left) / max(1, right - left)
        fraction = max(0.0, min(1.0, fraction))
        return self._from + fraction * (self._to - self._from)

    def _apply(self, value: float) -> None:
        snapped = round(value)
        changed = snapped != int(round(self._value))
        self._value = float(snapped)
        self._draw()
        if changed and self._command is not None:
            self._command(snapped)

    def _on_press(self, event) -> None:
        self._dragging = True
        self._apply(self._pick(event.x))

    def _on_drag(self, event) -> None:
        if self._dragging:
            self._apply(self._pick(event.x))

    def _on_release(self, _event=None) -> None:
        self._dragging = False


class StatCard(tk.Canvas):
    """Плашка с подписью и крупным значением.

    Числовые значения меняются плавно: счётчик «докручивается» до нового
    числа, а не перескакивает сразу.
    """

    def __init__(self, master, title: str, value: str = "—", height: int = 68, **kwargs):
        super().__init__(
            master,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=surface_of(master),
            **kwargs,
        )
        self._title = title
        self._value = value
        self._shown = value
        self._color = COLORS["text"]
        self._target = value
        self._timer = None
        self._numeric_from = None
        self._numeric_to = None
        self._progress = 1.0
        # шрифт подгоняется под ширину, чтобы длинные статусы не обрезались
        self._font = tkfont.Font(family="Segoe UI Semibold", size=19)

        self.bind("<Configure>", lambda _e: self._draw())

    def _fit(self, text: str, limit: float):
        """Уменьшает шрифт, а если места всё равно мало — обрезает с многоточием."""
        size = 19
        self._font.configure(size=size)
        while size > 12 and self._font.measure(text) > limit:
            size -= 1
            self._font.configure(size=size)
        if self._font.measure(text) <= limit:
            return text, self._font

        trimmed = text
        while trimmed and self._font.measure(trimmed + "…") > limit:
            trimmed = trimmed[:-1]
        return (trimmed + "…") if trimmed else "…", self._font

    @staticmethod
    def _is_number(text) -> bool:
        try:
            float(str(text).replace(" ", ""))
        except ValueError:
            return False
        return True

    def set(self, value: str, color: str | None = None) -> None:
        """Задаёт новое значение. Если оба значения числовые — анимирует."""
        self._color = color or COLORS["text"]
        self._target = value

        if not self._is_number(value) or not self._is_number(self._shown):
            self._shown = value
            self._numeric_to = None
            self._draw()
            return

        start = float(str(self._shown).replace(" ", ""))
        finish = float(str(value).replace(" ", ""))
        if abs(finish - start) < 1:
            self._shown = value
            self._numeric_to = None
            self._draw()
            return

        self._numeric_from = start
        self._numeric_to = finish
        self._progress = 0.0
        if self._timer is None:
            self._tick()

    def _tick(self) -> None:
        self._progress = min(1.0, self._progress + 0.24)
        if self._numeric_from is not None and self._numeric_to is not None:
            value = self._numeric_from + (self._numeric_to - self._numeric_from) * self._progress
            self._shown = str(int(round(value)))
        if self._progress >= 1.0:
            self._shown = self._target
            self._timer = None
            self._numeric_to = None
        else:
            self._timer = self.after(FRAME_MS, self._tick)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 4)
        height = max(self.winfo_height(), 4)

        rounded_rect(
            self,
            0.5,
            0.5,
            width - 0.5,
            height - 0.5,
            10,
            fill=COLORS["surface_alt"],
            outline=COLORS["border_soft"],
            width=1,
        )
        self.create_text(14, 15, text=self._title, anchor="w", fill=COLORS["muted"], font=FONT_TINY)

        text, font = self._fit(self._shown, width - 28)
        self.create_text(14, 43, text=text, anchor="w", fill=self._color, font=font)


class SectionTitle(tk.Frame):
    """Подпись раздела: мелкий заглавный текст и тонкая линия справа."""

    def __init__(self, master, text: str, **kwargs):
        bg = surface_of(master)
        super().__init__(master, bg=bg, **kwargs)
        self.columnconfigure(1, weight=1)

        tk.Label(
            self,
            text=text.upper(),
            bg=bg,
            fg=COLORS["muted"],
            font=FONT_SECTION,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        tk.Frame(self, height=1, bg=COLORS["border_soft"]).grid(
            row=0, column=1, sticky="ew", padx=(10, 0), pady=(6, 0)
        )


class Legend(tk.Frame):
    """Строка подсказки под панелью."""

    def __init__(self, master, text: str = "", **kwargs):
        bg = surface_of(master)
        super().__init__(master, bg=bg, **kwargs)
        self._label = tk.Label(
            self,
            text=text,
            bg=bg,
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
            justify="left",
        )
        self._label.grid(row=0, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)

    def set(self, text: str, color: str | None = None) -> None:
        self._label.configure(text=text, fg=color or COLORS["muted"])
