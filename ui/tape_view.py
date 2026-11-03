"""Лента машины Поста с плавной анимацией.

Раньше лента перерисовывалась целиком на каждом шаге: canvas очищался и
рисовался заново. Из-за этого картинка дёргалась и мерцала. Здесь сделано
иначе — элементы создаются один раз и потом только переставляются, а
положение ленты плавно догоняет каретку.
"""

from __future__ import annotations

import math
import time
import tkinter as tk

from postmachine.tape import Tape

from .theme import COLORS, FONT_CELL, FONT_MONO, FONT_TINY, mix, rounded_rect

FRAME_MS = 16
EASING = 13.0
SNAP_DISTANCE = 11.0
FLASH_SPEED = 2.6


class TapeView(tk.Canvas):
    """Полоса ячеек, которая едет под неподвижной кареткой."""

    CELL_W = 52
    CELL_H = 52
    GAP = 10
    RADIUS = 11
    TOP = 46

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            bg=COLORS["surface"],
            highlightthickness=0,
            bd=0,
            height=160,
            **kwargs,
        )
        self._tape: Tape | None = None
        self._center = 0.0          # где сейчас «висит» каретка в координатах ленты
        self._target = 0.0
        self._pool: dict[int, dict] = {}
        self._head: dict = {}
        self._flash: dict[int, float] = {}
        self._frame: str | None = None
        self._last_time = 0.0
        self._hint = None

        self.bind("<Configure>", lambda _event: self._relayout())

    # ------------------------------------------------------------ данные

    def show(self, tape: Tape | None) -> None:
        """Показывает новое состояние ленты, плавно переводя взгляд на каретку."""
        if tape is None:
            self._tape = None
            self._flash.clear()
            self._pool_clear()
            self._draw_hint()
            return

        old = self._tape
        self._tape = tape.copy()
        self._target = float(self._tape.head)

        if old is None:
            self._center = self._target
            self._clear_hint()
            self._sync()
        else:
            for position in self._changed_cells(old, self._tape):
                self._flash[position] = 1.0
            if abs(self._target - self._center) > SNAP_DISTANCE:
                self._center = self._target
            self._start()

    @staticmethod
    def _changed_cells(old: Tape, new: Tape) -> list[int]:
        """Ищет ячейки, которые поменяли значение между двумя снимками."""
        changed = []
        left = min(old.bounds()[0], new.bounds()[0], old.head, new.head) - 1
        right = max(old.bounds()[1], new.bounds()[1], old.head, new.head) + 1
        # если лента успела «убежать» далеко, вспышку не ищем — незачем гонять цикл
        if right - left > 512:
            return changed
        for position in range(left, right + 1):
            if old.get(position) != new.get(position):
                changed.append(position)
        return changed

    # ------------------------------------------------------------ анимация

    def _start(self) -> None:
        if self._frame is None:
            self._last_time = time.perf_counter()
            self._frame = self.after(FRAME_MS, self._tick)

    def _needs_animation(self) -> bool:
        return bool(self._flash) or abs(self._target - self._center) > 0.002

    def _tick(self) -> None:
        now = time.perf_counter()
        delta = min(0.05, max(0.001, now - self._last_time))
        self._last_time = now

        # экспоненциальное сглаживание — не зависит от частоты кадров
        distance = self._target - self._center
        if abs(distance) > SNAP_DISTANCE:
            self._center = self._target
        else:
            self._center += distance * (1.0 - math.exp(-EASING * delta))
            if abs(self._target - self._center) < 0.002:
                self._center = self._target

        for position in list(self._flash):
            self._flash[position] -= delta * FLASH_SPEED
            if self._flash[position] <= 0:
                del self._flash[position]

        self._sync()

        if self._needs_animation():
            self._frame = self.after(FRAME_MS, self._tick)
        else:
            self._frame = None

    # ------------------------------------------------------------ рисование

    def _visible_count(self) -> int:
        width = max(self.winfo_width(), 200)
        count = int((width - 24) // (self.CELL_W + self.GAP))
        return max(5, count if count % 2 else count - 1)

    def _range(self) -> tuple[int, int]:
        count = self._visible_count()
        middle = int(round(self._center))
        start = middle - count // 2
        return start, start + count - 1

    def _x_for(self, position: int) -> float:
        return self.winfo_width() / 2 + (position - self._center) * (self.CELL_W + self.GAP)

    def _clear_hint(self) -> None:
        if self._hint is not None:
            self.delete(self._hint)
            self._hint = None

    def _draw_hint(self) -> None:
        self.delete("all")
        self._pool.clear()
        self._head.clear()
        self._hint = self.create_text(
            self.winfo_width() / 2,
            self.winfo_height() / 2,
            text="Лента не загружена",
            fill=COLORS["muted"],
            font=("Segoe UI", 10),
        )

    def _pool_clear(self) -> None:
        for items in self._pool.values():
            for item in items.values():
                self.delete(item)
        for item in self._head.values():
            self.delete(item)
        self._pool.clear()
        self._head.clear()

    def _relayout(self) -> None:
        if self._tape is None:
            self._draw_hint()
            return
        self._sync()

    def _sync(self) -> None:
        if self._tape is None:
            return
        self._clear_hint()

        start, end = self._range()
        for position in list(self._pool):
            if position < start or position > end:
                for item in self._pool.pop(position).values():
                    self.delete(item)

        tape = self._tape
        top = self.TOP
        bottom = top + self.CELL_H

        for position in range(start, end + 1):
            value = tape.get(position)
            flash = self._flash.get(position, 0.0)
            items = self._pool.get(position)
            if items is None:
                items = {
                    "cell": rounded_rect(
                        self, 0, 0, 1, 1, self.RADIUS, fill=COLORS["cell"], outline=COLORS["cell_border"], width=1
                    ),
                    "digit": self.create_text(0, 0, text="0"),
                    "index": self.create_text(0, 0, text=""),
                }
                self._pool[position] = items

            x = self._x_for(position)
            left = x - self.CELL_W / 2
            right = x + self.CELL_W / 2

            self.coords(
                items["cell"],
                left + self.RADIUS, top, right - self.RADIUS, top,
                right, top, right, top + self.RADIUS,
                right, bottom - self.RADIUS, right, bottom,
                right - self.RADIUS, bottom, left + self.RADIUS, bottom,
                left, bottom, left, bottom - self.RADIUS,
                left, top + self.RADIUS, left, top,
            )

            base_fill = COLORS["cell_one"] if value else COLORS["cell"]
            fill = mix(base_fill, COLORS["accent"], flash * 0.55)
            outline = mix(COLORS["cell_border"], COLORS["accent"], flash)
            self.itemconfigure(items["cell"], fill=fill, outline=outline, width=1 + round(flash))

            self.coords(items["digit"], x, top + self.CELL_H / 2)
            self.itemconfigure(
                items["digit"],
                text=str(value),
                fill=COLORS["cell_one_text"] if value else COLORS["cell_text"],
                font=FONT_CELL,
            )

            self.coords(items["index"], x, bottom + 13)
            self.itemconfigure(items["index"], text=str(position), fill=COLORS["muted"], font=FONT_MONO)

        self._draw_head()

    def _draw_head(self) -> None:
        """Каретка всегда в центре: рисуем указатель и подсветку ячейки."""
        width = self.winfo_width()
        center = width / 2
        top = self.TOP

        if not self._head:
            self._head = {
                "arrow": self.create_polygon(0, 0, 0, 0, 0, 0, fill=COLORS["head"], outline=""),
                "label": self.create_text(0, 0, text="каретка", fill=COLORS["head"], font=FONT_TINY),
            }

        items = self._head
        self.coords(
            items["arrow"],
            center, top - 8,
            center - 7, top - 20,
            center + 7, top - 20,
        )
        self.coords(items["label"], center, top - 30)
        self.itemconfigure(items["label"], text="каретка", fill=COLORS["head"], font=FONT_TINY)

        # чтобы указатель не прятался под ячейками
        self.tag_raise(items["arrow"])
        self.tag_raise(items["label"])
