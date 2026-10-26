"""Проверяем готовые примеры из examples.py."""

import pytest

from postmachine.errors import ProgramValidationError
from postmachine.examples import get_example
from postmachine.machine import PostMachine
from postmachine.program import parse_program
from postmachine.tape import Tape


def run_example(key: str) -> PostMachine:
    example = get_example(key)
    machine = PostMachine(parse_program(example.program), Tape.from_string(example.tape), example.max_steps)
    machine.run()
    return machine


def test_addition():
    machine = run_example("addition")
    assert machine.halted is True
    assert machine.tape.to_string().rstrip("0") == "111111"


def test_decrement():
    machine = run_example("decrement")
    assert machine.tape.to_string().rstrip("0") == "1111"


def test_find_one():
    machine = run_example("find_one")
    assert machine.tape.head == 3


def test_infinite_stops_by_limit():
    machine = run_example("infinite")
    assert machine.halted is True
    assert machine.steps == 300
    assert "лимит" in machine.reason.lower()


def test_broken_program_raises_error():
    example = get_example("broken")
    with pytest.raises(ProgramValidationError):
        parse_program(example.program)
