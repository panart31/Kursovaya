"""Учебная реализация машины Поста.

Пакет разбит на три части:

* ``tape`` — бесконечная лента;
* ``program`` — разбор и проверка программы;
* ``machine`` — сам интерпретатор.
"""

from .errors import (
    ExecutionError,
    PostMachineError,
    ProgramSyntaxError,
    ProgramValidationError,
    TapeFormatError,
)
from .examples import EXAMPLES, Example, example_titles, get_example
from .machine import PostMachine, TraceEntry
from .program import (
    BranchCommand,
    Command,
    MoveCommand,
    Program,
    StopCommand,
    WriteCommand,
    parse_program,
)
from .tape import Tape

__all__ = [
    "BranchCommand",
    "Command",
    "EXAMPLES",
    "Example",
    "ExecutionError",
    "MoveCommand",
    "PostMachine",
    "PostMachineError",
    "Program",
    "ProgramSyntaxError",
    "ProgramValidationError",
    "StopCommand",
    "Tape",
    "TapeFormatError",
    "TraceEntry",
    "WriteCommand",
    "example_titles",
    "get_example",
    "parse_program",
]
