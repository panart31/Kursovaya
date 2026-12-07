# -*- coding: utf-8 -*-
"""Хранение сохранённых запусков в SQLite."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "history.db"


class Storage:
    """Сохраняет программы и результаты запусков в базе SQLite."""

    def __init__(self, path: str | Path = DB_PATH) -> None:
        """Открывает базу и создаёт таблицу, если её ещё нет."""
        self.path = str(path)
        self._create_table()

    def _connect(self) -> sqlite3.Connection:
        """Создаёт соединение с базой и включает доступ по имени столбца."""
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _create_table(self) -> None:
        """Создаёт таблицу запусков с нужными полями."""
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    program TEXT NOT NULL,
                    tape TEXT NOT NULL,
                    result TEXT NOT NULL,
                    steps INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    step_limit INTEGER NOT NULL DEFAULT 1000
                )
                """
            )
            # в старых базах колонки нет — добавляю её на ходу
            columns = [row[1] for row in
                       connection.execute("PRAGMA table_info(runs)").fetchall()]
            if "step_limit" not in columns:
                connection.execute(
                    "ALTER TABLE runs ADD COLUMN step_limit INTEGER NOT NULL DEFAULT 1000"
                )

    def save(self, title: str, program: str, tape: str, result: str,
             steps: int, step_limit: int = 1000) -> int:
        """Сохраняет один запуск и возвращает его номер."""
        created_at = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO runs (title, program, tape, result, steps, "
                "created_at, step_limit) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (title, program, tape, result, steps, created_at, step_limit),
            )
            return int(cursor.lastrowid)

    def all(self) -> list[dict]:
        """Возвращает все сохранённые запуски, новые сверху."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, result, steps, created_at FROM runs "
                "ORDER BY id DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get(self, run_id: int) -> dict | None:
        """Возвращает полную запись по номеру или None."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, program, tape, result, steps, created_at, "
                "step_limit FROM runs WHERE id = ?",
                (run_id,),
            ).fetchone()
        return dict(row) if row is not None else None

    def delete(self, run_id: int) -> None:
        """Удаляет одну запись по номеру."""
        with self._connect() as connection:
            connection.execute("DELETE FROM runs WHERE id = ?", (run_id,))

    def clear(self) -> None:
        """Удаляет все сохранённые запуски."""
        with self._connect() as connection:
            connection.execute("DELETE FROM runs")
