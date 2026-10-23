"""Разбор и хранение программы машины Поста.

Программа — это набор пронумерованных команд. Поддерживается обычная
запись со стрелкой::

    1. ? -> 2, 3
    2. R -> 1
    3. 1 -> 4
    4. !

Кроме ``->`` можно писать ``→`` и ``=>``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import ProgramSyntaxError, ProgramValidationError

LABEL_RE = re.compile(r"^\s*(\d+)\s*(?:[.)]|\s)\s*(.*)$")
WRITE_RE = re.compile(r"^([01])\s*->\s*(\d+)$")
MOVE_RE = re.compile(r"^(L|R|Л|П)\s*->\s*(\d+)$")
BRANCH_RE = re.compile(r"^\?\s*->\s*(\d+)\s*,\s*(\d+)$")

COMMENT_MARKS = ("#", "//")


@dataclass(frozen=True)
class Command:
    """Базовая команда. От неё наследуются четыре вида команд."""

    label: int
    line: int = 0

    def targets(self) -> tuple[int, ...]:
        return ()

    def source_text(self) -> str:
        return ""

    def describe(self) -> str:
        return ""


@dataclass(frozen=True)
class WriteCommand(Command):
    """Записать значение в текущую ячейку."""

    value: int = 1
    target: int = 0

    def targets(self) -> tuple[int, ...]:
        return (self.target,)

    def source_text(self) -> str:
        return f"{self.value} -> {self.target}"

    def describe(self) -> str:
        return f"записать {self.value}, переход к {self.target}"


@dataclass(frozen=True)
class MoveCommand(Command):
    """Сдвинуть каретку влево или вправо."""

    direction: int = 1
    target: int = 0

    def targets(self) -> tuple[int, ...]:
        return (self.target,)

    def source_text(self) -> str:
        letter = "R" if self.direction == 1 else "L"
        return f"{letter} -> {self.target}"

    def describe(self) -> str:
        side = "вправо" if self.direction == 1 else "влево"
        return f"сдвиг {side}, переход к {self.target}"


@dataclass(frozen=True)
class BranchCommand(Command):
    """Проверить ячейку и выбрать следующую команду."""

    if_one: int = 0
    if_zero: int = 0

    def targets(self) -> tuple[int, ...]:
        return (self.if_one, self.if_zero)

    def source_text(self) -> str:
        return f"? -> {self.if_one}, {self.if_zero}"

    def describe(self) -> str:
        return f"если 1 — к {self.if_one}, иначе — к {self.if_zero}"


@dataclass(frozen=True)
class StopCommand(Command):
    """Остановить машину."""

    def source_text(self) -> str:
        return "!"

    def describe(self) -> str:
        return "останов"


class Program:
    """Готовая программа: команды упорядочены по номерам."""

    def __init__(self, commands: dict[int, Command]):
        self._commands = dict(sorted(commands.items()))

    def __contains__(self, label: int) -> bool:
        return label in self._commands

    def __getitem__(self, label: int) -> Command:
        return self._commands[label]

    def __iter__(self):
        return iter(self._commands.values())

    def __len__(self) -> int:
        return len(self._commands)

    @property
    def labels(self) -> list[int]:
        return list(self._commands)

    def get(self, label: int) -> Command | None:
        return self._commands.get(label)

    def line_of(self, label: int) -> int | None:
        """Номер строки в исходном тексте — пригодится для подсветки."""
        command = self._commands.get(label)
        if command is None or command.line <= 0:
            return None
        return command.line

    def to_text(self) -> str:
        """Собирает программу обратно в текст."""
        lines = []
        for command in self._commands.values():
            lines.append(f"{command.label}. {command.source_text()}")
        return "\n".join(lines)

    def unreachable(self) -> list[int]:
        """Команды, до которых нельзя дойти из команды 1."""
        seen: set[int] = set()
        stack = [1]
        while stack:
            label = stack.pop()
            if label in seen or label not in self._commands:
                continue
            seen.add(label)
            stack.extend(target for target in self._commands[label].targets() if target)
        return sorted(set(self._commands) - seen)


def _normalize(body: str) -> str:
    body = body.replace("→", "->").replace("=>", "->").replace("➞", "->")
    body = re.sub(r"\s+", " ", body).strip()
    return body


def _parse_body(label: int, body: str, line: int) -> Command:
    body = _normalize(body)
    upper = body.upper()

    if body == "!" or upper in ("STOP", "СТОП"):
        return StopCommand(label=label, line=line)

    match = WRITE_RE.match(body)
    if match:
        return WriteCommand(label=label, line=line, value=int(match.group(1)), target=int(match.group(2)))

    match = MOVE_RE.match(body)
    if match:
        letter = match.group(1).upper()
        direction = 1 if letter in ("R", "П") else -1
        return MoveCommand(label=label, line=line, direction=direction, target=int(match.group(2)))

    match = BRANCH_RE.match(body)
    if match:
        return BranchCommand(
            label=label,
            line=line,
            if_one=int(match.group(1)),
            if_zero=int(match.group(2)),
        )

    raise ProgramSyntaxError(
        "не удалось разобрать команду. Примеры: '1 -> 2', 'L -> 3', '? -> 4, 5', '!'",
        line,
    )


def parse_program(text: str) -> Program:
    """Разбирает текст программы и проверяет ссылки на команды."""
    commands: dict[int, Command] = {}

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line
        for mark in COMMENT_MARKS:
            if mark in line:
                line = line.split(mark, 1)[0]
        line = line.strip()
        if not line:
            continue

        match = LABEL_RE.match(line)
        if not match:
            raise ProgramSyntaxError(
                "строка должна начинаться с номера команды, например '1. 1 -> 2'",
                line_number,
            )

        label = int(match.group(1))
        body = match.group(2).strip()
        if not body:
            raise ProgramSyntaxError("после номера команды нет самой команды", line_number)
        if label <= 0:
            raise ProgramSyntaxError("номер команды должен быть больше нуля", line_number)
        if label in commands:
            raise ProgramSyntaxError(f"команда {label} уже была объявлена выше", line_number)

        commands[label] = _parse_body(label, body, line_number)

    if not commands:
        raise ProgramValidationError("программа пустая")

    if 1 not in commands:
        raise ProgramValidationError("в программе нет команды с номером 1 — с неё начинается работа")

    for command in commands.values():
        for target in command.targets():
            if target and target not in commands:
                raise ProgramValidationError(
                    f"команда {command.label} ссылается на несуществующую команду {target}",
                    command.line,
                )

    return Program(commands)
