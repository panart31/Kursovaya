# -*- coding: utf-8 -*-
"""Тесты хранения истории запусков и логирования."""
import logging

from ui_qt.logging_setup import setup_logging
from ui_qt.storage import Storage


def test_save_and_get(tmp_path):
    storage = Storage(tmp_path / "history.db")
    run_id = storage.save("Пример", "q0 1 -> qz _ N", "|1", "Готово", 1)
    run = storage.get(run_id)
    assert run["title"] == "Пример"
    assert run["program"].startswith("q0")
    assert run["tape"] == "|1"
    assert run["steps"] == 1
    assert run["created_at"]


def test_list_is_empty_at_start(tmp_path):
    assert Storage(tmp_path / "history.db").all() == []


def test_list_returns_newest_first(tmp_path):
    storage = Storage(tmp_path / "history.db")
    first = storage.save("Первый", "p", "|1", "ok", 1)
    second = storage.save("Второй", "p", "|1", "ok", 2)
    rows = storage.all()
    assert [row["id"] for row in rows] == [second, first]


def test_delete_one(tmp_path):
    storage = Storage(tmp_path / "history.db")
    first = storage.save("Первый", "p", "|1", "ok", 1)
    second = storage.save("Второй", "p", "|1", "ok", 2)
    storage.delete(first)
    assert [row["id"] for row in storage.all()] == [second]
    assert storage.get(first) is None


def test_clear_all(tmp_path):
    storage = Storage(tmp_path / "history.db")
    storage.save("Первый", "p", "|1", "ok", 1)
    storage.save("Второй", "p", "|1", "ok", 2)
    storage.clear()
    assert storage.all() == []


def test_storage_keeps_data_after_reopen(tmp_path):
    path = tmp_path / "history.db"
    Storage(path).save("Пример", "p", "|1", "ok", 3)
    assert len(Storage(path).all()) == 1


def test_logging_writes_to_file(tmp_path):
    path = tmp_path / "app.log"
    logger = logging.getLogger("turing_test_logger")
    logger.handlers.clear()
    logger = setup_logging(path)
    logger.info("проверка записи")
    for handler in logger.handlers:
        handler.flush()
    assert "проверка записи" in path.read_text(encoding="utf-8")
