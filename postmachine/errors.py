"""Исключения, которые используются в проекте."""

from __future__ import annotations


class PostMachineError(Exception):
    """Общая ошибка для всех модулей машины Поста."""


class TapeFormatError(PostMachineError):
    """Некорректная строка ленты или попытка записать не 0/1."""


class ProgramSyntaxError(PostMachineError):
    """Ошибка синтаксиса в одной строке программы."""

    def __init__(self, message: str, line: int | None = None):
        self.message = message
        self.line = line
        if line is None:
            text = message
        else:
            text = f"Строка {line}: {message}"
        super().__init__(text)


class ProgramValidationError(PostMachineError):
    """Программа разобрана, но работать с ней нельзя."""

    def __init__(self, message: str, line: int | None = None):
        self.message = message
        self.line = line
        if line is None:
            text = message
        else:
            text = f"Строка {line}: {message}"
        super().__init__(text)


class ExecutionError(PostMachineError):
    """Ошибка, которая возникла во время выполнения программы."""
