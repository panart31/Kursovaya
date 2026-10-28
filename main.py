"""Точка входа в программу.

Запуск:
    python main.py
"""

from __future__ import annotations

import sys

from ui.app import run


def main() -> int:
    """Запускает графический интерфейс."""
    return run()


if __name__ == "__main__":
    sys.exit(main())
