# -*- coding: utf-8 -*-
"""Тесты веб-версии: страницы, выполнение, ошибки и история."""

import pytest
from fastapi.testclient import TestClient

from ui_qt.storage import Storage
from web.app import create_app

PROGRAM = """1. ? -> 2, 3
2. R -> 1
3. 1 -> 4
4. !"""


@pytest.fixture()
def client(tmp_path):
    """Клиент с отдельной базой в временной папке."""
    app = create_app(Storage(tmp_path / "web.db"))
    return TestClient(app)


def test_index_opens(client):
    """Главная страница отдаётся и содержит форму."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Машина Поста" in response.text
    assert "Программа и лента" in response.text


def test_health(client):
    """Служебная проверка отвечает ok."""
    assert client.get("/health").json() == {"status": "ok"}


def test_example_fills_form(client):
    """Готовый пример подставляет свою программу."""
    response = client.get("/?example=addition")
    assert response.status_code == 200
    assert "Сложение" in response.text


def test_run_program(client):
    """Программа выполняется и показывает журнал шагов."""
    response = client.post("/run", data={
        "title": "Проверка",
        "program": PROGRAM,
        "tape": "111",
        "limit": "1000",
    })
    assert response.status_code == 200
    assert "Результат" in response.text
    assert "Журнал выполнения" in response.text


def test_run_bad_program(client):
    """Ошибка разбора показывается на странице, приложение не падает."""
    response = client.post("/run", data={
        "title": "Ошибка",
        "program": "1. -> 2",
        "tape": "1",
        "limit": "10",
    })
    assert response.status_code == 200
    assert "Ошибка" in response.text


def test_save_and_history(client):
    """Сохранённый запуск виден в истории."""
    client.post("/save", data={
        "title": "Мой запуск",
        "program": PROGRAM,
        "tape": "111",
        "result": "Команда останова",
        "steps": "5",
    })
    page = client.get("/")
    assert "Мой запуск" in page.text


def test_delete_run(client):
    """Запись удаляется из истории."""
    client.post("/save", data={
        "title": "Удаляемый",
        "program": PROGRAM,
        "tape": "111",
        "result": "Команда останова",
        "steps": "5",
    })
    client.post("/history/1/delete")
    assert "Удаляемый" not in client.get("/").text


def test_load_run(client):
    """Загруженный запуск возвращается в поля формы."""
    client.post("/save", data={
        "title": "Загружаемый",
        "program": PROGRAM,
        "tape": "111",
        "result": "Команда останова",
        "steps": "5",
    })
    page = client.get("/?run_id=1")
    assert "Загружаемый" in page.text


def test_tape_frames(client):
    """Страница отдаёт кадры ленты для анимации."""
    response = client.post("/run", data={
        "title": "Лента",
        "program": PROGRAM,
        "tape": "111",
        "limit": "1000",
    })
    assert 'id="tapeFrames"' in response.text
    assert 'id="tapePlay"' in response.text
    assert "tape-viewport" in response.text
