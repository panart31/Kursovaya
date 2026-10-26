"""Готовые примеры программ для демонстрации работы машины."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    """Один пример: программа, начальная лента и пояснение."""

    key: str
    title: str
    description: str
    program: str
    tape: str
    max_steps: int = 100_000


ADDITION = """\
# Сложение двух унарных чисел.
# На ленте записано 1110111: слева 3 единицы, справа тоже 3.
# Ноль между блоками — разделитель. Ожидаемый результат: 111111.
1. ? -> 2, 3
2. R -> 1
3. 1 -> 4
4. R -> 5
5. ? -> 6, 7
6. R -> 5
7. L -> 8
8. 0 -> 9
9. !
"""

DECREMENT = """\
# Вычитание единицы из унарного числа.
# Каретка идёт вправо до первого нуля, затем возвращается
# на последнюю единицу и стирает её.
1. ? -> 2, 5
2. R -> 3
3. ? -> 2, 4
4. L -> 5
5. 0 -> 6
6. !
"""

FIND_ONE = """\
# Поиск первой единицы справа от каретки.
# Каретка просто двигается вправо, пока не встретит 1.
1. ? -> 3, 2
2. R -> 1
3. !
"""

INFINITE = """\
# Бесконечный цикл: каретка всё время идёт вправо.
# Нужен для проверки ограничителя шагов.
1. R -> 1
"""

BROKEN = """\
# В этом примере специально допущена ошибка:
# команда 2 ссылается на несуществующую команду 4.
1. ? -> 2, 3
2. 1 -> 4
3. !
"""


EXAMPLES: list[Example] = [
    Example(
        key="addition",
        title="Сложение унарных чисел",
        description=(
            "Складывает два унарных числа, записанных через ноль. "
            "На ленте 1110111 получится 1111110 (шесть единиц)."
        ),
        program=ADDITION,
        tape="1110111",
    ),
    Example(
        key="decrement",
        title="Вычитание единицы",
        description="Убирает последнюю единицу унарного числа: 11111 превращается в 1111.",
        program=DECREMENT,
        tape="11111",
    ),
    Example(
        key="find_one",
        title="Поиск первой единицы",
        description="Двигает каретку вправо, пока она не встанет на первую единицу.",
        program=FIND_ONE,
        tape="0001",
    ),
    Example(
        key="infinite",
        title="Бесконечный цикл",
        description="Демонстрирует остановку по лимиту шагов: программа не завершается сама.",
        program=INFINITE,
        tape="0",
        max_steps=300,
    ),
    Example(
        key="broken",
        title="Программа с ошибкой",
        description="Пример неудачной программы: ссылка на команду 4, которой нет.",
        program=BROKEN,
        tape="1",
    ),
]

_BY_KEY = {example.key: example for example in EXAMPLES}


def get_example(key: str) -> Example:
    """Возвращает пример по ключу."""
    return _BY_KEY[key]


def example_titles() -> list[str]:
    """Список названий для выпадающего списка."""
    return [example.title for example in EXAMPLES]
