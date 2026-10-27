"""Рисует ленту машины Поста на Canvas."""

from __future__ import annotations

import tkinter as tk

from postmachine.tape import Tape

from .theme import COLORS, FONT_MONO_SMALL


class TapeView(tk.Canvas):
    """Полоса ячеек с кареткой и номерами позиций."""

    CELL_W = 48
    CELL_H = 46
    GAP = 4
    TOP = 44

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            bg=COLORS["tape_bg"],
            highlightthickness=0,
            height=126,
            **kwargs,
        )
        self._tape: Tape | None = None
        self.bind("<Configure>", lambda event: self.redraw())

    def show(self, tape: Tape | None) -> None:
        """Запоминает ленту и перерисовывает её."""
        self._tape = tape.copy() if tape is not None else None
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        width = self.winfo_width()
        if width <= 10:
            return
        if self._tape is None:
            self.create_text(
                width / 2,
                self.winfo_height() / 2,
                text="Лента не загружена",
                fill=COLORS["muted"],
                font=("Segoe UI", 10),
            )
            return

        tape = self._tape
        head = tape.head
        left_bound, right_bound = tape.bounds()

        count = max(7, (width - 28) // (self.CELL_W + self.GAP))
        if count % 2 == 0:
            count -= 1

        start = head - count // 2
        end = start + count - 1

        # если вся лента помещается, показываем её целиком, а не только вокруг каретки
        if right_bound - left_bound + 4 <= count:
            start = left_bound - 2
            end = start + count - 1
            if end < head:
                end = head
                start = end - count + 1

        center_x = width // 2
        middle = (start + end) / 2

        if left_bound < start:
            self.create_text(14, self.TOP + self.CELL_H / 2, text="…", fill=COLORS["muted"], font=("Segoe UI", 14))
        if right_bound > end:
            self.create_text(width - 14, self.TOP + self.CELL_H / 2, text="…", fill=COLORS["muted"], font=("Segoe UI", 14))

        for position in range(start, end + 1):
            value = tape.get(position)
            x = center_x + (position - middle) * (self.CELL_W + self.GAP)
            x1 = x - self.CELL_W / 2
            y1 = self.TOP
            x2 = x + self.CELL_W / 2
            y2 = self.TOP + self.CELL_H

            is_head = position == head
            fill = COLORS["cell_one"] if value else COLORS["cell"]
            outline = COLORS["accent"] if is_head else COLORS["cell_border"]
            line_width = 2 if is_head else 1

            self.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=line_width)

            text_color = COLORS["accent_dark"] if value else "#94a3b8"
            font = ("Consolas", 16, "bold") if value else ("Consolas", 14)
            self.create_text(x, (y1 + y2) / 2, text=str(value), fill=text_color, font=font)

            self.create_text(
                x,
                y2 + 12,
                text=str(position),
                fill=COLORS["muted"],
                font=FONT_MONO_SMALL,
            )

            if is_head:
                self.create_polygon(
                    x,
                    y1 - 10,
                    x - 8,
                    y1 - 22,
                    x + 8,
                    y1 - 22,
                    fill=COLORS["head"],
                    outline="",
                )
                self.create_text(
                    x,
                    y1 - 32,
                    text="каретка",
                    fill=COLORS["head"],
                    font=("Segoe UI", 8, "bold"),
                )
