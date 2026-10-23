"""Тесты разбора программы."""

import pytest

from postmachine.errors import ProgramSyntaxError, ProgramValidationError
from postmachine.program import (
    BranchCommand,
    MoveCommand,
    StopCommand,
    WriteCommand,
    parse_program,
)


def test_parse_all_command_types():
    program = parse_program(
        """
        1. 1 -> 2
        2. ? -> 3, 4
        3. L -> 5
        4. R -> 5
        5. !
        """
    )
    assert isinstance(program[1], WriteCommand)
    assert isinstance(program[2], BranchCommand)
    assert isinstance(program[3], MoveCommand)
    assert program[3].direction == -1
    assert program[4].direction == 1
    assert isinstance(program[5], StopCommand)
    assert len(program) == 5


def test_arrow_and_letter_aliases():
    program = parse_program("1. 1 → 2\n2. П -> 3\n3. !")
    assert program[1].target == 2
    assert program[2].direction == 1


def test_comments_are_ignored():
    program = parse_program("# комментарий\n1. R -> 1  # ещё комментарий\n")
    assert len(program) == 1


def test_duplicate_label():
    with pytest.raises(ProgramSyntaxError):
        parse_program("1. R -> 1\n1. !")


def test_line_without_label():
    with pytest.raises(ProgramSyntaxError):
        parse_program("R -> 1")


def test_unknown_command():
    with pytest.raises(ProgramSyntaxError):
        parse_program("1. X -> 2\n2. !")


def test_empty_program():
    with pytest.raises(ProgramValidationError):
        parse_program("   \n# только комментарий")


def test_program_must_start_from_one():
    with pytest.raises(ProgramValidationError):
        parse_program("2. R -> 2")


def test_target_must_exist():
    with pytest.raises(ProgramValidationError):
        parse_program("1. R -> 7\n2. !")


def test_zero_target_is_allowed():
    program = parse_program("1. R -> 0")
    assert program[1].target == 0


def test_unreachable_commands():
    program = parse_program("1. !\n2. R -> 2")
    assert program.unreachable() == [2]


def test_to_text_roundtrip():
    source = "1. ? -> 2, 3\n2. L -> 1\n3. !"
    program = parse_program(source)
    assert parse_program(program.to_text()).to_text() == source


def test_line_numbers_are_kept():
    program = parse_program("1. 1 -> 2\n\n2. !")
    assert program.line_of(2) == 3
