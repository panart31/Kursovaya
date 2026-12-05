# -*- coding: utf-8 -*-
"""Точка входа в программу.

Запуск: python main.py
Демонстрация без окна: python main.py --demo
"""
from __future__ import annotations

import argparse
import sys


def main() -> int:
    """Выбирает графический или демонстрационный режим."""
    parser = argparse.ArgumentParser(description="Интерпретатор машины Поста")
    parser.add_argument("--demo", action="store_true",
                        help="прогнать пример без графического окна")
    args = parser.parse_args()

    if args.demo:
        from ui_qt.demo import run_demo

        return run_demo()

    from ui_qt.main_window import run_app

    return run_app()


if __name__ == "__main__":
    sys.exit(main())
