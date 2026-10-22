"""Лента машины Поста.

Лента считается бесконечной в обе стороны. Держать бесконечность в памяти
не получится, поэтому храним только единицы: если позиции нет в словаре,
значит в ячейке лежит ноль.
"""

from __future__ import annotations

from .errors import TapeFormatError


class Tape:
    """Лента с кареткой.

    Позиции нумеруются целыми числами, каретка указывает на одну из ячеек.
    """

    def __init__(self, cells: dict[int, int] | None = None, head: int = 0):
        self._cells: dict[int, int] = {}
        if cells:
            for position, value in cells.items():
                if value not in (0, 1):
                    raise TapeFormatError("Ячейка может хранить только 0 или 1")
                if value:
                    self._cells[int(position)] = 1
        self.head = int(head)

    @classmethod
    def from_string(cls, text: str | None) -> "Tape":
        """Строит ленту по строке.

        Разрешены символы ``0``, ``1``, пробел, точка и подчёркивание.
        Вертикальная черта ``|`` задаёт начальную позицию каретки.
        """
        if text is None:
            text = ""

        text = text.strip()
        cells: dict[int, int] = {}
        head: int | None = None
        position = 0

        for char in text:
            if char == "|":
                if head is not None:
                    raise TapeFormatError(
                        "В строке ленты допустим только один маркер каретки '|'"
                    )
                head = position
            elif char in "01":
                if char == "1":
                    cells[position] = 1
                position += 1
            elif char in " _.":
                position += 1
            else:
                raise TapeFormatError(f"Неизвестный символ ленты: {char!r}")

        if head is None:
            head = 0

        if head > position:
            raise TapeFormatError("Маркер каретки стоит за пределами ленты")

        return cls(cells, head)

    def get(self, position: int | None = None) -> int:
        """Возвращает значение ячейки (по умолчанию — под кареткой)."""
        if position is None:
            position = self.head
        return self._cells.get(position, 0)

    def set(self, value: int, position: int | None = None) -> None:
        """Записывает 0 или 1 в ячейку."""
        if value not in (0, 1):
            raise TapeFormatError("Записать можно только 0 или 1")
        if position is None:
            position = self.head

        if value:
            self._cells[position] = 1
        else:
            self._cells.pop(position, None)

    def move(self, direction: int) -> None:
        """Сдвигает каретку на -1 (влево) или +1 (вправо)."""
        if direction not in (-1, 1):
            raise TapeFormatError("Каретка может двигаться только на -1 или +1")
        self.head += direction

    def bounds(self) -> tuple[int, int]:
        """Минимальная и максимальная занятые позиции (включая каретку)."""
        if not self._cells:
            return self.head, self.head
        return min(min(self._cells), self.head), max(max(self._cells), self.head)

    def window(self, radius: int = 8) -> list[tuple[int, int]]:
        """Окно ячеек вокруг каретки для отрисовки."""
        left = self.head - radius
        right = self.head + radius
        return [(position, self.get(position)) for position in range(left, right + 1)]

    def to_string(self) -> str:
        """Строка ленты от крайней левой до крайней правой занятой ячейки."""
        left, right = self.bounds()
        return "".join("1" if self.get(position) else "0" for position in range(left, right + 1))

    def to_display(self, radius: int = 6) -> str:
        """Короткая строка для журнала: каретка выделена квадратными скобками."""
        parts = []
        for position in range(self.head - radius, self.head + radius + 1):
            symbol = "1" if self.get(position) else "0"
            parts.append(f"[{symbol}]" if position == self.head else symbol)
        return "".join(parts)

    def copy(self) -> "Tape":
        """Копия ленты (нужна для сброса и тестов)."""
        return Tape(self._cells, self.head)

    def __len__(self) -> int:
        return len(self._cells)

    def __repr__(self) -> str:
        return f"Tape(head={self.head}, cells={self.to_string()!r})"
