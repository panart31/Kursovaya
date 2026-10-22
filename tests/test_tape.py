"""Тесты ленты."""

import pytest

from postmachine.errors import TapeFormatError
from postmachine.tape import Tape


def test_from_string_creates_cells():
    tape = Tape.from_string("1101")
    assert [tape.get(i) for i in range(4)] == [1, 1, 0, 1]
    assert tape.head == 0


def test_from_string_understands_spaces_and_underscores():
    tape = Tape.from_string("1_01")
    assert tape.to_string() == "1001"


def test_head_marker():
    tape = Tape.from_string("110|11")
    assert tape.head == 3
    assert tape.to_string() == "11011"


def test_two_head_markers_error():
    with pytest.raises(TapeFormatError):
        Tape.from_string("1|1|0")


def test_unknown_symbol_error():
    with pytest.raises(TapeFormatError):
        Tape.from_string("10a1")


def test_get_and_set():
    tape = Tape()
    assert tape.get() == 0
    tape.set(1)
    assert tape.get() == 1
    tape.set(0)
    assert tape.get() == 0


def test_set_only_zero_or_one():
    tape = Tape()
    with pytest.raises(TapeFormatError):
        tape.set(2)


def test_move():
    tape = Tape()
    tape.move(1)
    tape.move(1)
    tape.move(-1)
    assert tape.head == 1


def test_bounds_and_trimmed_string():
    tape = Tape({2: 1, 3: 1}, head=5)
    assert tape.bounds() == (2, 5)
    assert tape.to_string() == "1100"


def test_display_marks_head():
    tape = Tape({0: 1, 1: 1, 2: 0}, head=1)
    assert "[1]" in tape.to_display(radius=1)


def test_copy_is_independent():
    tape = Tape.from_string("11")
    copy = tape.copy()
    copy.set(0, 0)
    assert tape.get(0) == 1
    assert copy.get(0) == 0


def test_empty_tape():
    tape = Tape()
    assert len(tape) == 0
    assert tape.to_string() == "0"
    assert tape.bounds() == (0, 0)
