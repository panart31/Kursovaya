# -*- coding: utf-8 -*-
"""Рисую ленту машины Поста и анимирую сдвиг каретки."""
from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

CELL_W = 56
CELL_H = 54
COUNT = 9
MARGIN = 18


class TapeWidget(QWidget):
    """Виджет ленты: ячейки, символы, номера позиций и каретка."""

    def __init__(self, parent=None) -> None:
        """Создаёт пустую ленту и готовит анимацию сдвига."""
        super().__init__(parent)
        self._cells: list[tuple[int, str]] = []
        self._head_pos: int | None = None
        self._head_index = COUNT // 2
        self._slide = 0.0
        self._colors = {
            "bg": "#ffffff",
            "cell": "#f3f5f9",
            "border": "#c9d1de",
            "text": "#1b2433",
            "muted": "#7b8798",
            "accent": "#0f766e",
        }
        self._animation = QPropertyAnimation(self, b"slide", self)
        self._animation.setDuration(220)

    def set_colors(self, colors: dict) -> None:
        """Применяет цвета текущей темы."""
        self._colors.update(colors)
        self.update()

    def set_tape(self, tape, animate: bool = True) -> None:
        """Показывает окно ленты вокруг каретки и запускает анимацию."""
        old_head = self._head_pos
        head = tape.head
        start = head - COUNT // 2
        self._cells = [(position, str(tape.get(position)))
                       for position in range(start, start + COUNT)]
        self._head_index = head - start
        self._head_pos = head
        if animate and old_head is not None and old_head != head:
            delta = head - old_head
            self._animation.stop()
            self._animation.setStartValue(float(-delta * CELL_W))
            self._animation.setEndValue(0.0)
            self._animation.start()
        else:
            self._slide = 0.0
            self.update()

    def _get_slide(self) -> float:
        """Возвращает текущий сдвиг ленты в пикселях."""
        return self._slide

    def _set_slide(self, value: float) -> None:
        """Меняет сдвиг ленты и перерисовывает виджет."""
        self._slide = value
        self.update()

    slide = Property(float, _get_slide, _set_slide)

    def minimumSizeHint(self) -> QSize:
        """Задаёт минимальную высоту под одну строку ячеек."""
        return QSize(COUNT * CELL_W + 2 * MARGIN, CELL_H + 52)

    def paintEvent(self, _event) -> None:
        """Рисует ячейки, символы и указатель каретки."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(self._colors["bg"]))

        total = len(self._cells)
        width = total * CELL_W
        left = (self.width() - width) / 2 + self._slide
        top = 34
        font = QFont("Consolas", 16)
        small = QFont("Segoe UI", 8)

        for index, (position, symbol) in enumerate(self._cells):
            x = left + index * CELL_W
            rect = QRectF(x + 4, top, CELL_W - 8, CELL_H)
            is_head = index == self._head_index
            painter.setPen(QPen(QColor(self._colors["accent"] if is_head
                                       else self._colors["border"]), 2))
            painter.setBrush(QColor(self._colors["cell"]))
            painter.drawRoundedRect(rect, 8, 8)

            painter.setPen(QColor(self._colors["text"]))
            painter.setFont(font)
            painter.drawText(rect, Qt.AlignCenter, symbol)

            painter.setPen(QColor(self._colors["muted"]))
            painter.setFont(small)
            painter.drawText(QRectF(x, top + CELL_H - 2, CELL_W, 16),
                             Qt.AlignCenter, str(position))

        if 0 <= self._head_index < total:
            center = left + self._head_index * CELL_W + CELL_W / 2
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(self._colors["accent"]))
            from PySide6.QtCore import QPointF

            painter.drawPolygon([
                QPointF(center - 9, top - 18),
                QPointF(center + 9, top - 18),
                QPointF(center, top - 2),
            ])
