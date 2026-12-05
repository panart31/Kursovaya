# -*- coding: utf-8 -*-
"""Демонстрационный запуск машины Поста без графического окна."""
from __future__ import annotations

from postmachine.examples import get_example
from postmachine.machine import PostMachine
from postmachine.program import parse_program
from postmachine.tape import Tape

from .logging_setup import setup_logging
from .storage import Storage


def run_demo() -> int:
    """Прогоняет пример сложения, сохраняет результат и печатает отчёт."""
    logger = setup_logging()
    storage = Storage()
    example = get_example("addition")
    program = parse_program(example.program)
    tape = Tape.from_string(example.tape)
    machine = PostMachine(program, tape, example.max_steps)
    machine.run()

    print("Машина Поста — демонстрационный запуск")
    print(f"Пример: {example.title}")
    print(f"Шагов: {machine.steps}")
    print(f"Статус: {machine.status}")
    print(f"Лента: {machine.tape.to_string()}")
    print(f"Сообщение: {machine.reason}")

    run_id = storage.save(
        example.title,
        example.program,
        example.tape,
        machine.reason or machine.status,
        machine.steps,
    )
    print(f"Сохранено в базу: №{run_id}, всего записей: {len(storage.all())}")
    logger.info("Демо завершено, запуск №%s", run_id)
    return 0
