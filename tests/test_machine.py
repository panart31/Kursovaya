"""Тесты исполнителя."""

from postmachine.machine import PostMachine
from postmachine.program import parse_program
from postmachine.tape import Tape


def make_machine(source: str, tape: str = "", max_steps: int = 1000) -> PostMachine:
    return PostMachine(parse_program(source), Tape.from_string(tape), max_steps)


def test_write_command():
    machine = make_machine("1. 1 -> 2\n2. !", "0")
    machine.step()
    assert machine.tape.get() == 1
    assert machine.pc == 2


def test_move_command():
    machine = make_machine("1. R -> 2\n2. !", "0")
    machine.step()
    assert machine.tape.head == 1


def test_branch_true_and_false():
    program = "1. ? -> 2, 3\n2. !\n3. !"
    machine = make_machine(program, "1")
    machine.step()
    assert machine.pc == 2

    machine = make_machine(program, "0")
    machine.step()
    assert machine.pc == 3


def test_stop_command():
    machine = make_machine("1. !")
    machine.step()
    assert machine.halted is True
    assert machine.reason == "Команда останова"


def test_transition_to_zero_stops_machine():
    machine = make_machine("1. R -> 0")
    machine.step()
    assert machine.halted is True
    assert machine.reason == "Переход к команде 0"


def test_step_returns_trace_entry():
    machine = make_machine("1. 1 -> 2\n2. !", "0")
    entry = machine.step()
    assert entry is not None
    assert entry.step == 1
    assert entry.label == 1
    assert entry.head == 0
    assert entry.command == "1 -> 2"


def test_run_makes_all_steps():
    machine = make_machine("1. 1 -> 2\n2. R -> 3\n3. !", "0")
    trace = machine.run()
    assert len(trace) == 3
    assert machine.halted is True
    assert machine.steps == 3


def test_run_with_limit():
    machine = make_machine("1. R -> 1", "0")
    trace = machine.run(limit=5)
    assert len(trace) == 5
    assert machine.halted is False


def test_max_steps_limit():
    machine = make_machine("1. R -> 1", "0", max_steps=10)
    machine.run()
    assert machine.halted is True
    assert machine.steps == 10
    assert "лимит" in machine.reason.lower()


def test_reset_returns_to_start():
    machine = make_machine("1. R -> 1", "0")
    machine.run(limit=3)
    machine.reset()
    assert machine.steps == 0
    assert machine.pc == 1
    assert machine.tape.head == 0


def test_status_texts():
    machine = make_machine("1. !")
    assert machine.status == "Готова"
    machine.step()
    assert machine.status == "Команда останова"
