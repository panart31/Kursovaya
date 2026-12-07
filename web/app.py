# -*- coding: utf-8 -*-
"""Веб-версия интерпретатора машины Поста на FastAPI."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from postmachine.errors import PostMachineError
from postmachine.examples import EXAMPLES, get_example
from postmachine.machine import PostMachine
from postmachine.program import parse_program
from postmachine.tape import Tape
from ui_qt.storage import Storage

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

DEFAULT_PROGRAM = """1. ? -> 2, 3
2. R -> 1
3. 1 -> 4
4. !"""


def split_display(text):
    """Разбираю строку журнала: символы клеток и номер клетки под кареткой."""
    cells = []
    head = 0
    for symbol in text:
        if symbol == "[":
            head = len(cells)
        elif symbol not in "[]":
            cells.append(symbol)
    return cells, head


def make_frames(trace, limit=200):
    """Собираю кадры ленты из журнала шагов: символы клеток и позиция головки."""
    frames = []
    for entry in trace:
        cells, head = split_display(entry.tape)
        frames.append({"cells": cells, "left": entry.head - head, "head": head})
    if not frames:
        return [{"cells": ["0"], "head": 0}]
    step = max(1, len(frames) // limit)
    sampled = frames[::step]
    if sampled[-1] is not frames[-1]:
        sampled.append(frames[-1])
    left = min(f["left"] for f in sampled) - 3
    right = max(f["left"] + len(f["cells"]) for f in sampled) + 5
    width = right - left
    result = []
    for frame in sampled:
        cells = ["0"] * width
        for index, symbol in enumerate(frame["cells"]):
            position = frame["left"] + index - left
            if 0 <= position < width:
                cells[position] = symbol
        result.append({"cells": cells, "head": frame["left"] + frame["head"] - left})
    return result


def create_app(storage: Storage | None = None) -> FastAPI:
    """Создать приложение с указанным или обычным хранилищем."""
    storage = storage or Storage()

    app = FastAPI(title="Машина Поста", description="Веб-интерпретатор машины Поста")
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    app.state.storage = storage

    def render(request: Request, program: str = DEFAULT_PROGRAM, tape: str = "111",
               limit: int = 1000, title: str = "Новый запуск", result=None,
               error: str = "", message: str = ""):
        """Собрать страницу с текущими данными и историей."""
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "program": program,
                "tape": tape,
                "limit": limit,
                "title": title,
                "result": result,
                "error": error,
                "message": message,
                "examples": EXAMPLES,
                "history": storage.all(),
            },
        )

    @app.get("/")
    def index(request: Request, example: str = "", run_id: int | None = None,
              message: str = ""):
        """Главная страница: форма, примеры и история."""
        if example:
            item = get_example(example)
            return render(request, item.program, item.tape, item.max_steps,
                          item.title, message=message)
        if run_id is not None:
            run = storage.get(run_id)
            if run is not None:
                return render(request, run["program"], run["tape"],
                              run.get("step_limit", 1000), run["title"],
                              message=f"Загружен запуск №{run['id']}")
        return render(request, message=message)

    @app.post("/run")
    def run_program(request: Request, program: str = Form(""),
                    tape: str = Form(""), limit: int = Form(1000),
                    title: str = Form("")):
        """Выполнить программу и показать результат с журналом шагов."""
        try:
            parsed = parse_program(program)
            start_tape = Tape.from_string(tape)
            machine = PostMachine(parsed, start_tape, max(1, limit))
            trace = machine.run()
        except PostMachineError as error:
            return render(request, program, tape, limit, title, error=str(error))
        frames = make_frames(trace)
        result = {
            "frames": json.dumps(frames, ensure_ascii=False),
            "status": machine.status,
            "steps": machine.steps,
            "reason": machine.reason or machine.error or machine.status,
            "tape": machine.tape.to_string(),
            "head": machine.tape.head,
            "trace": trace[-200:],
        }
        return render(request, program, tape, limit, title, result=result)

    @app.post("/save")
    def save_run(title: str = Form(""), program: str = Form(""),
                 tape: str = Form(""), result: str = Form(""),
                 steps: int = Form(0), limit: int = Form(1000)):
        """Сохранить текущий запуск в базу SQLite."""
        storage.save(title or "Без названия", program, tape, result, steps, limit)
        return RedirectResponse("/?message=Запуск сохранён в базу", status_code=303)

    @app.post("/history/{run_id}/delete")
    def delete_run(run_id: int):
        """Удалить одну запись истории."""
        storage.delete(run_id)
        return RedirectResponse("/?message=Запись удалена", status_code=303)

    @app.post("/history/clear")
    def clear_history():
        """Очистить всю историю запусков."""
        storage.clear()
        return RedirectResponse("/?message=История очищена", status_code=303)

    @app.get("/health")
    def health():
        """Проверка, что сервис запущен."""
        return {"status": "ok"}

    return app


app = create_app()
