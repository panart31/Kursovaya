"""Исполнитель машины Поста.

Класс :class:`PostMachine` хранит текущее состояние (лента, номер команды,
количество шагов) и умеет делать один шаг или выполнять программу целиком.
"""

from __future__ import annotations

from dataclasses import dataclass

from .program import BranchCommand, MoveCommand, Program, StopCommand, WriteCommand
from .tape import Tape


@dataclass
class TraceEntry:
    """Одна строка журнала выполнения."""

    step: int
    label: int
    command: str
    action: str
    head: int
    tape: str


class PostMachine:
    """Интерпретатор программы машины Поста."""

    def __init__(self, program: Program, tape: Tape | None = None, max_steps: int = 100_000):
        self.program = program
        self.max_steps = max_steps
        self._initial_tape = (tape or Tape()).copy()
        self.tape = self._initial_tape.copy()
        self.pc = 1
        self.steps = 0
        self.halted = False
        self.reason = ""
        self.error: str | None = None

    def reset(self, tape: Tape | None = None) -> None:
        """Возвращает машину в начальное состояние."""
        if tape is not None:
            self._initial_tape = tape.copy()
        self.tape = self._initial_tape.copy()
        self.pc = 1
        self.steps = 0
        self.halted = False
        self.reason = ""
        self.error = None

    @property
    def status(self) -> str:
        """Текст состояния для интерфейса."""
        if self.error:
            return "Ошибка"
        if self.halted:
            return self.reason or "Остановлена"
        if self.steps == 0:
            return "Готова"
        return "Выполняется"

    def step(self) -> TraceEntry | None:
        """Выполняет одну команду.

        Возвращает запись журнала или ``None``, если машина уже остановлена.
        """
        if self.halted:
            return None

        if self.steps >= self.max_steps:
            self.halted = True
            self.reason = f"Превышен лимит шагов ({self.max_steps})"
            return None

        command = self.program.get(self.pc)
        if command is None:
            self.halted = True
            if self.pc == 0:
                self.reason = "Переход к команде 0"
            else:
                self.error = f"Команда {self.pc} не найдена"
                self.reason = "Ошибка выполнения"
            return None

        action = self._execute(command)
        self.steps += 1

        # переход к команде 0 по стандарту означает останов
        if not self.halted and self.pc == 0:
            self.halted = True
            self.reason = "Переход к команде 0"

        return TraceEntry(
            step=self.steps,
            label=command.label,
            command=command.source_text(),
            action=action,
            head=self.tape.head,
            tape=self.tape.to_display(),
        )

    def _execute(self, command) -> str:
        """Меняет состояние машины по одной команде."""
        if isinstance(command, WriteCommand):
            self.tape.set(command.value)
            self.pc = command.target
            return f"записано {command.value}, переход к {command.target}"

        if isinstance(command, MoveCommand):
            self.tape.move(command.direction)
            self.pc = command.target
            side = "вправо" if command.direction == 1 else "влево"
            return f"сдвиг {side}, переход к {command.target}"

        if isinstance(command, BranchCommand):
            value = self.tape.get()
            self.pc = command.if_one if value == 1 else command.if_zero
            return f"в ячейке {value}, переход к {self.pc}"

        if isinstance(command, StopCommand):
            self.halted = True
            self.reason = "Команда останова"
            return "останов"

        raise TypeError(f"Неизвестный тип команды: {type(command).__name__}")

    def run(self, limit: int | None = None) -> list[TraceEntry]:
        """Выполняет программу до останова или до указанного числа шагов."""
        trace: list[TraceEntry] = []
        while not self.halted:
            if limit is not None and len(trace) >= limit:
                break
            entry = self.step()
            if entry is None:
                break
            trace.append(entry)
        return trace

    def __repr__(self) -> str:
        return (
            f"PostMachine(pc={self.pc}, steps={self.steps}, "
            f"halted={self.halted}, head={self.tape.head})"
        )
