# -*- coding: utf-8 -*-
"""Настройка логирования в файл и консоль."""
from __future__ import annotations

import logging
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent.parent / "post.log"


def setup_logging(path: str | Path = LOG_PATH) -> logging.Logger:
    """Создаёт логгер приложения с записью в файл и консоль."""
    logger = logging.getLogger("post_app")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%d.%m.%Y %H:%M:%S"
    )
    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    return logger
