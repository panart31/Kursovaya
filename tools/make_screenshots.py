"""Снимает скриншоты окна для отчёта.

Запускать из корня проекта:
    python tools/make_screenshots.py
"""

from __future__ import annotations

import os
import sys
import time

from PIL import ImageGrab

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from postmachine.examples import get_example  # noqa: E402
from ui.app import PostMachineApp  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "screenshots")


def grab(app: PostMachineApp, filename: str) -> None:
    """Ждёт перерисовку окна и сохраняет клиентскую область."""
    # даём анимациям доиграть перед снимком
    end = time.time() + 0.7
    while time.time() < end:
        app.update_idletasks()
        app.update()
        time.sleep(0.01)

    x = app.winfo_rootx()
    y = app.winfo_rooty()
    width = app.winfo_width()
    height = app.winfo_height()

    scale = app.winfo_fpixels("1i") / 96.0
    box = (
        int(round(x * scale)),
        int(round(y * scale)),
        int(round((x + width) * scale)),
        int(round((y + height) * scale)),
    )

    image = ImageGrab.grab(bbox=box)
    path = os.path.join(OUT_DIR, filename)
    image.save(path)
    print("saved", path, image.size)


def run_to_end(app: PostMachineApp) -> None:
    """Выполняет программу до останова и заполняет журнал."""
    machine = app._ensure_machine()
    if machine is None:
        return
    while not machine.halted:
        entry = machine.step()
        if entry is not None:
            app._append_log(entry)
    app._refresh_state()
    app._finish()


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    app = PostMachineApp()
    # окно ставим в левый верхний угол, чтобы его не перекрыл
    # водяной знак «Активация Windows» в правом нижнем углу экрана
    app.geometry("1440x910+30+30")
    app.attributes("-topmost", True)
    app.lift()

    # 1. Пример сложения в процессе выполнения
    app._load_example(get_example("addition"))
    for _ in range(6):
        app._make_step()
    grab(app, "01_main.png")

    # 2. Завершённый пример
    app._load_example(get_example("addition"))
    run_to_end(app)
    grab(app, "02_finished.png")

    # 3. Ошибка в программе
    app._load_example(get_example("broken"))
    grab(app, "03_error.png")

    # 4. Бесконечный пример: остановка по лимиту
    app._load_example(get_example("infinite"))
    run_to_end(app)
    grab(app, "04_limit.png")

    app.destroy()


if __name__ == "__main__":
    main()
