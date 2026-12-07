# -*- coding: utf-8 -*-
"""Главное окно интерпретатора машины Поста на PySide6."""
from __future__ import annotations

import logging
import re
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QObject, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from postmachine.errors import (
    ProgramSyntaxError,
    ProgramValidationError,
    TapeFormatError,
)
from postmachine.examples import EXAMPLES, get_example
from postmachine.machine import PostMachine
from postmachine.program import parse_program
from postmachine.tape import Tape

from .logging_setup import setup_logging
from .storage import Storage
from .tape_view import TapeWidget

LIGHT = """
QMainWindow, QWidget { background: #f5f7fb; color: #1b2433;
    font-family: 'Segoe UI'; font-size: 10pt; }
QLabel#title { font-size: 15pt; font-weight: 600; }
QLabel#muted { color: #6b7688; }
QPlainTextEdit, QLineEdit, QSpinBox, QComboBox {
    background: #ffffff; border: 1px solid #c9d1de; border-radius: 6px;
    padding: 4px; selection-background-color: #d7f3ef; }
QPlainTextEdit#code { font-family: Consolas; font-size: 11pt; }
QPushButton { background: #ffffff; border: 1px solid #c9d1de; border-radius: 6px;
    padding: 6px 12px; }
QPushButton:hover { border-color: #0f766e; color: #0f766e; }
QPushButton#accent { background: #0f766e; color: #ffffff; border: none; }
QPushButton#accent:hover { background: #0b5d56; }
QTabWidget::pane { border: 1px solid #d5dbe6; border-radius: 6px; }
QTabBar::tab { padding: 6px 14px; }
QTabBar::tab:selected { color: #0f766e; font-weight: 600; }
QTableWidget { background: #ffffff; border: 1px solid #d5dbe6;
    alternate-background-color: #f7f9fd; gridline-color: #e3e8f1; }
QHeaderView::section { background: #eef2f9; border: none; padding: 5px; }
QSlider::groove:horizontal { height: 4px; background: #d5dbe6; border-radius: 2px; }
QSlider::handle:horizontal { width: 16px; margin: -6px 0; border-radius: 8px;
    background: #0f766e; }
"""

DARK = """
QMainWindow, QWidget { background: #111827; color: #e6ebf5;
    font-family: 'Segoe UI'; font-size: 10pt; }
QLabel#title { font-size: 15pt; font-weight: 600; }
QLabel#muted { color: #93a0b5; }
QPlainTextEdit, QLineEdit, QSpinBox, QComboBox {
    background: #1b2436; color: #e6ebf5; border: 1px solid #2e3b54;
    border-radius: 6px; padding: 4px; selection-background-color: #145e56; }
QPlainTextEdit#code { font-family: Consolas; font-size: 11pt; }
QPushButton { background: #1b2436; color: #e6ebf5; border: 1px solid #2e3b54;
    border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { border-color: #2dd4bf; color: #7ee0d3; }
QPushButton#accent { background: #0f766e; color: #ffffff; border: none; }
QPushButton#accent:hover { background: #0b5d56; }
QTabWidget::pane { border: 1px solid #2e3b54; border-radius: 6px; }
QTabBar::tab { padding: 6px 14px; color: #93a0b5; }
QTabBar::tab:selected { color: #7ee0d3; font-weight: 600; }
QTableWidget { background: #151f31; color: #e6ebf5; border: 1px solid #2e3b54;
    alternate-background-color: #1a2539; gridline-color: #26324a; }
QHeaderView::section { background: #1f2b42; color: #cbd6e8; border: none; padding: 5px; }
QSlider::groove:horizontal { height: 4px; background: #2e3b54; border-radius: 2px; }
QSlider::handle:horizontal { width: 16px; margin: -6px 0; border-radius: 8px;
    background: #2dd4bf; }
"""

PALETTES = {
    "light": {
        "bg": "#f5f7fb", "cell": "#ffffff", "border": "#c9d1de",
        "text": "#1b2433", "muted": "#6b7688", "accent": "#0f766e",
    },
    "dark": {
        "bg": "#111827", "cell": "#1b2436", "border": "#2e3b54",
        "text": "#e6ebf5", "muted": "#93a0b5", "accent": "#2dd4bf",
    },
}


class LogEmitter(QObject):
    """Передаёт сообщения логгера в текстовое поле интерфейса."""

    message = Signal(str)


class QtLogHandler(logging.Handler):
    """Обработчик logging, который пишет строки в окно программы."""

    def __init__(self, emitter: LogEmitter) -> None:
        """Запоминает объект, через который сообщения попадут в окно."""
        super().__init__()
        self.emitter = emitter

    def emit(self, record: logging.LogRecord) -> None:
        """Форматирует запись и отправляет её в интерфейс."""
        self.emitter.message.emit(self.format(record))


class HistoryDialog(QDialog):
    """Окно истории: список сохранённых запусков и работа с ними."""

    def __init__(self, storage: Storage, logger: logging.Logger, parent=None) -> None:
        """Создаёт таблицу истории и кнопки управления."""
        super().__init__(parent)
        self.storage = storage
        self.logger = logger
        self.loaded_id: int | None = None
        self.setWindowTitle("История запусков")
        self.resize(760, 420)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["№", "Дата", "Название", "Результат", "Шагов"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        load_button = QPushButton("Загрузить")
        load_button.setObjectName("accent")
        load_button.clicked.connect(self._load)
        delete_button = QPushButton("Удалить")
        delete_button.clicked.connect(self._delete)
        clear_button = QPushButton("Очистить всё")
        clear_button.clicked.connect(self._clear)
        close_button = QPushButton("Закрыть")
        close_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(load_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(clear_button)
        buttons.addStretch()
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Сохранённые запуски"))
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        """Перечитывает записи из базы и заполняет таблицу."""
        rows = self.storage.all()
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [str(row["id"]), row["created_at"], row["title"],
                      row["result"], str(row["steps"])]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in (0, 4):
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(index, column, item)

    def _selected_id(self) -> int | None:
        """Возвращает номер выбранной записи или None."""
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return int(item.text()) if item is not None else None

    def _load(self) -> None:
        """Загружает выбранный запуск и закрывает окно."""
        run_id = self._selected_id()
        if run_id is None:
            QMessageBox.information(self, "История", "Выберите запись в таблице.")
            return
        self.loaded_id = run_id
        self.accept()

    def _delete(self) -> None:
        """Удаляет выбранную запись после подтверждения."""
        run_id = self._selected_id()
        if run_id is None:
            QMessageBox.information(self, "История", "Выберите запись в таблице.")
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранный запуск?")
        if answer != QMessageBox.Yes:
            return
        self.storage.delete(run_id)
        self.logger.info("Удалён запуск №%s", run_id)
        self.refresh()

    def _clear(self) -> None:
        """Удаляет всю историю после подтверждения."""
        answer = QMessageBox.question(self, "Очистка", "Удалить все сохранённые запуски?")
        if answer != QMessageBox.Yes:
            return
        self.storage.clear()
        self.logger.info("История запусков очищена")
        self.refresh()


class MainWindow(QMainWindow):
    """Главное окно: редактор программы, лента, журнал и история."""

    def __init__(self) -> None:
        """Создаёт интерфейс, подключает БД и логирование."""
        super().__init__()
        self.storage = Storage()
        self.logger = setup_logging()
        self.emitter = LogEmitter()
        self.emitter.message.connect(self._append_app_log)
        handler = QtLogHandler(self.emitter)
        handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s",
                                               datefmt="%H:%M:%S"))
        self.logger.addHandler(handler)

        self.machine: PostMachine | None = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.running = False
        self.theme = "light"
        self.current_title = "Ручной запуск"

        self._build_ui()
        self._apply_theme()
        self.load_example("addition")
        self.logger.info("Приложение запущено")

    def _build_ui(self) -> None:
        """Собирает все элементы окна."""
        self.setWindowTitle("Машина Поста — интерпретатор")
        self.resize(1180, 820)

        title = QLabel("Машина Поста")
        title.setObjectName("title")
        subtitle = QLabel("пошаговый интерпретатор машины Поста")
        subtitle.setObjectName("muted")

        self.example_combo = QComboBox()
        for example in EXAMPLES:
            self.example_combo.addItem(example.title, example.key)
        self.example_combo.currentIndexChanged.connect(
            lambda _index: self.load_example(self.example_combo.currentData())
        )

        open_button = QPushButton("Открыть")
        open_button.clicked.connect(self._open_file)
        save_button = QPushButton("Сохранить файл")
        save_button.clicked.connect(self._save_file)
        history_button = QPushButton("История")
        history_button.clicked.connect(self._open_history)
        theme_button = QPushButton("Тема")
        theme_button.clicked.connect(self._toggle_theme)
        self.theme_button = theme_button

        top = QHBoxLayout()
        top.addWidget(title)
        top.addSpacing(12)
        top.addWidget(subtitle)
        top.addStretch()
        top.addWidget(QLabel("Пример:"))
        top.addWidget(self.example_combo)
        top.addWidget(open_button)
        top.addWidget(save_button)
        top.addWidget(history_button)
        top.addWidget(theme_button)

        self.editor = QPlainTextEdit()
        self.editor.setObjectName("code")
        self.editor.textChanged.connect(self._invalidate)
        self.editor.setFont(QFont("Consolas", 11))

        self.tape_edit = QLineEdit()
        self.tape_edit.textChanged.connect(self._invalidate)
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, 100000)
        self.limit_spin.setValue(1000)
        self.limit_spin.valueChanged.connect(self._invalidate)

        self.description = QLabel()
        self.description.setObjectName("muted")
        self.description.setWordWrap(True)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("Программа"))
        left_layout.addWidget(self.editor, 1)
        tape_row = QHBoxLayout()
        tape_row.addWidget(QLabel("Начальная лента:"))
        tape_row.addWidget(self.tape_edit, 1)
        tape_row.addWidget(QLabel("Лимит шагов:"))
        tape_row.addWidget(self.limit_spin)
        left_layout.addLayout(tape_row)
        left_layout.addWidget(self.description)

        self.tape_widget = TapeWidget()
        self.state_label = QLabel("Команда: 1")
        self.steps_label = QLabel("Шагов: 0")
        self.symbol_label = QLabel("Ячейка: 0")
        self.message_label = QLabel("Машина готова к запуску.")
        self.message_label.setObjectName("muted")
        self.message_effect = QGraphicsOpacityEffect(self.message_label)
        self.message_label.setGraphicsEffect(self.message_effect)
        self.message_animation = QPropertyAnimation(self.message_effect, b"opacity")
        self.message_animation.setDuration(300)
        self.message_animation.setEasingCurve(QEasingCurve.OutCubic)

        status_row = QHBoxLayout()
        status_row.addWidget(self.state_label)
        status_row.addSpacing(18)
        status_row.addWidget(self.steps_label)
        status_row.addSpacing(18)
        status_row.addWidget(self.symbol_label)
        status_row.addStretch()

        self.step_button = QPushButton("Шаг")
        self.step_button.clicked.connect(self.step_once)
        self.run_button = QPushButton("Пуск")
        self.run_button.setObjectName("accent")
        self.run_button.clicked.connect(self.toggle_run)
        self.reset_button = QPushButton("Сброс")
        self.reset_button.clicked.connect(self.reset_machine)
        self.save_db_button = QPushButton("Сохранить в БД")
        self.save_db_button.clicked.connect(self.save_to_db)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 10)
        self.speed_slider.setValue(6)
        self.speed_slider.setFixedWidth(150)
        speed_label = QLabel("Скорость")

        controls = QHBoxLayout()
        controls.addWidget(self.step_button)
        controls.addWidget(self.run_button)
        controls.addWidget(self.reset_button)
        controls.addWidget(self.save_db_button)
        controls.addStretch()
        controls.addWidget(speed_label)
        controls.addWidget(self.speed_slider)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("Лента"))
        right_layout.addWidget(self.tape_widget)
        right_layout.addLayout(status_row)
        right_layout.addLayout(controls)
        right_layout.addWidget(self.message_label)
        right_layout.addStretch()

        top_area = QSplitter(Qt.Horizontal)
        top_area.addWidget(left)
        top_area.addWidget(right)
        top_area.setSizes([520, 620])

        self.log_table = QTableWidget(0, 5)
        self.log_table.setHorizontalHeaderLabels(
            ["Шаг", "Команда", "Действие", "Позиция", "Лента"]
        )
        self.log_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.log_table.setAlternatingRowColors(True)

        self.app_log = QPlainTextEdit()
        self.app_log.setReadOnly(True)
        self.app_log.setMaximumBlockCount(500)

        tabs = QTabWidget()
        tabs.addTab(self.log_table, "Журнал выполнения")
        tabs.addTab(self.app_log, "Лог приложения")

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(top_area)
        splitter.addWidget(tabs)
        splitter.setSizes([560, 260])

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top)
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)

    def _apply_theme(self) -> None:
        """Применяет светлую или тёмную таблицу стилей."""
        self.setStyleSheet(LIGHT if self.theme == "light" else DARK)
        self.tape_widget.set_colors(PALETTES[self.theme])

    def _toggle_theme(self) -> None:
        """Переключает тему оформления."""
        self.theme = "dark" if self.theme == "light" else "light"
        self._apply_theme()
        self.logger.info("Тема переключена: %s", self.theme)

    def _append_app_log(self, text: str) -> None:
        """Добавляет строку в панель лога."""
        self.app_log.appendPlainText(text)

    def _set_message(self, text: str) -> None:
        """Показывает сообщение с короткой анимацией появления."""
        self.message_label.setText(text)
        self.message_animation.stop()
        self.message_animation.setStartValue(0.15)
        self.message_animation.setEndValue(1.0)
        self.message_animation.start()

    def _invalidate(self) -> None:
        """Сбрасывает исполнитель после изменения программы или ленты."""
        if self.machine is not None:
            self.machine = None
            self._set_message("Параметры изменились — нажмите «Шаг» или «Пуск».")

    def load_example(self, key: str) -> None:
        """Загружает готовый пример в редактор и на ленту."""
        if not key:
            return
        example = get_example(key)
        self.current_title = example.title
        self.editor.setPlainText(example.program)
        self.tape_edit.setText(example.tape)
        self.limit_spin.setValue(example.max_steps)
        self.description.setText(example.description)
        self.machine = None
        self._clear_log()
        self._set_message("Пример загружен. Нажмите «Шаг» или «Пуск».")
        self.logger.info("Загружен пример: %s", example.title)

    def _build_machine(self) -> bool:
        """Разбирает программу и ленту, создаёт исполнитель."""
        try:
            program = parse_program(self.editor.toPlainText())
            tape = Tape.from_string(self.tape_edit.text())
            self.machine = PostMachine(program, tape, self.limit_spin.value())
        except (ProgramSyntaxError, ProgramValidationError, TapeFormatError,
                ValueError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))
            self.logger.warning("Ошибка разбора: %s", error)
            return False
        self.tape_widget.set_tape(self.machine.tape, animate=False)
        self._update_status()
        return True

    def _ensure_machine(self) -> bool:
        """Создаёт исполнитель, если его ещё нет."""
        if self.machine is None:
            return self._build_machine()
        return True

    def step_once(self) -> None:
        """Выполняет один шаг машины."""
        if not self._ensure_machine():
            return
        entry = self.machine.step()
        if entry is None:
            self._stop_run()
            self._update_status()
            self._set_message(self._stop_message())
            return
        self._append_trace(entry)
        self.tape_widget.set_tape(self.machine.tape)
        self._update_status()
        self.logger.info("Шаг %s: %s", entry.step, entry.action)
        if self.machine.halted:
            self._stop_run()
            self._set_message(self._stop_message())

    def _append_trace(self, entry) -> None:
        """Добавляет строку журнала выполнения в таблицу."""
        row = self.log_table.rowCount()
        self.log_table.insertRow(row)
        values = [
            str(entry.step), str(entry.label), entry.action,
            str(entry.head), entry.tape,
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            if column in (0, 3):
                item.setTextAlignment(Qt.AlignCenter)
            self.log_table.setItem(row, column, item)
        self.log_table.scrollToBottom()

    def _clear_log(self) -> None:
        """Очищает таблицу журнала выполнения."""
        self.log_table.setRowCount(0)

    def _update_status(self) -> None:
        """Обновляет состояние, число шагов и текущий символ."""
        if self.machine is None:
            return
        self.state_label.setText(f"Команда: {self.machine.pc}")
        self.steps_label.setText(f"Шагов: {self.machine.steps}")
        self.symbol_label.setText(f"Ячейка: {self.machine.tape.get()}")

    def toggle_run(self) -> None:
        """Запускает или останавливает автоматическое выполнение."""
        if self.running:
            self._stop_run()
            return
        if not self._ensure_machine():
            return
        self.running = True
        self.run_button.setText("Пауза")
        self.timer.start(self._interval())
        self.logger.info("Запуск автоматического выполнения")

    def _interval(self) -> int:
        """Возвращает интервал таймера по положению ползунка."""
        return max(60, 620 - self.speed_slider.value() * 55)

    def _tick(self) -> None:
        """Один шаг по таймеру."""
        if self.machine is None:
            self._stop_run()
            return
        entry = self.machine.step()
        if entry is None:
            self._stop_run()
            self._update_status()
            self._set_message(self._stop_message())
            self.logger.info("Останов: %s", self._stop_message())
            return
        self._append_trace(entry)
        self.tape_widget.set_tape(self.machine.tape)
        self._update_status()
        if self.machine.halted:
            self._stop_run()
            self._set_message(self._stop_message())
            self.logger.info("Останов: %s", self._stop_message())

    def _stop_run(self) -> None:
        """Останавливает таймер автоматического выполнения."""
        self.timer.stop()
        self.running = False
        self.run_button.setText("Пуск")

    def reset_machine(self) -> None:
        """Возвращает машину к начальной ленте."""
        if self.machine is None:
            self._build_machine()
            return
        self.machine.reset()
        self._clear_log()
        self.tape_widget.set_tape(self.machine.tape, animate=False)
        self._update_status()
        self._set_message("Машина сброшена.")
        self.logger.info("Машина сброшена")

    def _stop_message(self) -> str:
        """Возвращает понятное сообщение о состоянии машины."""
        if self.machine is None:
            return ""
        if self.machine.error:
            return self.machine.error
        return self.machine.reason or "Машина остановлена."

    def save_to_db(self) -> None:
        """Сохраняет текущий запуск в базу SQLite."""
        if not self._ensure_machine():
            return
        result = self._stop_message()
        run_id = self.storage.save(
            self.current_title,
            self.editor.toPlainText(),
            self.tape_edit.text(),
            result,
            self.machine.steps,
        )
        self._set_message(f"Запуск сохранён в базу, №{run_id}.")
        self.logger.info("Сохранён запуск №%s", run_id)

    def _open_history(self) -> None:
        """Открывает окно истории и загружает выбранный запуск."""
        dialog = HistoryDialog(self.storage, self.logger, self)
        if dialog.exec() != QDialog.Accepted or dialog.loaded_id is None:
            return
        run = self.storage.get(dialog.loaded_id)
        if run is None:
            return
        self.current_title = run["title"]
        self.editor.setPlainText(run["program"])
        self.tape_edit.setText(run["tape"])
        self.machine = None
        self._clear_log()
        self._set_message(f"Загружен запуск №{run['id']} от {run['created_at']}.")
        self.logger.info("Загружен запуск №%s", run["id"])

    def _open_file(self) -> None:
        """Открывает программу из текстового файла."""
        path, _ = QFileDialog.getOpenFileName(self, "Открыть программу",
                                              "", "Текст (*.txt);;Все файлы (*)")
        if not path:
            return
        try:
            data = Path(path).read_bytes()
        except OSError as error:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл: {error}")
            return
        # блокнот сохраняет по-разному, поэтому пробую обе частые кодировки
        text = None
        for encoding in ("utf-8-sig", "cp1251"):
            try:
                text = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            QMessageBox.warning(self, "Ошибка",
                                "Не удалось прочитать файл: неизвестная кодировка")
            return
        tape, limit, program = split_header(text)
        self.editor.setPlainText(program)
        if tape:
            self.tape_edit.setText(tape)
        if limit is not None:
            self.limit_spin.setValue(limit)
        self.current_title = Path(path).name
        # старая трассировка относится к прошлой программе, её нужно убрать
        self._clear_log()
        self._set_message(f"Открыт файл: {self.current_title}")
        self.logger.info("Открыт файл: %s", path)

    def _save_file(self) -> None:
        """Сохраняет программу в текстовый файл."""
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить программу",
                                              "program.txt", "Текст (*.txt)")
        if not path:
            return
        # ленту и лимит пишу комментариями — парсер их пропускает
        _, _, program = split_header(self.editor.toPlainText())
        tape = self.tape_edit.text().strip()
        text = (f"# лента: {tape}" + "\n" + f"# лимит: {self.limit_spin.value()}"
                + "\n" + "\n" + program)
        try:
            Path(path).write_text(text, encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить файл: {error}")
            return
        self.current_title = Path(path).name
        self._set_message(f"Программа сохранена: {self.current_title}")
        self.logger.info("Программа сохранена: %s", path)

    def closeEvent(self, event) -> None:
        """Останавливает таймер и пишет запись в лог при закрытии."""
        self._stop_run()
        self.logger.info("Приложение закрыто")
        for handler in list(self.logger.handlers):
            if isinstance(handler, QtLogHandler):
                self.logger.removeHandler(handler)
        super().closeEvent(event)


TAPE_LINE = re.compile(r"^\s*#\s*лента\s*:\s*(.*)$", re.IGNORECASE)
LIMIT_LINE = re.compile(r"^\s*#\s*лимит\s*:\s*(\d+)\s*$", re.IGNORECASE)


def split_header(text):
    """Отделяю от текста строки с начальной лентой и лимитом шагов.

    Эти две строки записываются в файл как комментарии, поэтому парсер
    программы их и так пропускает. Возвращаю ленту, лимит и чистый текст.
    """
    tape = None
    limit = None
    body = []
    for line in text.splitlines():
        found = TAPE_LINE.match(line)
        if found:
            tape = found.group(1).strip()
            continue
        found = LIMIT_LINE.match(line)
        if found:
            limit = int(found.group(1))
            continue
        body.append(line)
    program = "\n".join(body).strip()
    if program:
        program += "\n"
    return tape, limit, program


def run_app() -> int:
    """Создаёт приложение Qt и показывает главное окно."""
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    code = app.exec()
    window.deleteLater()
    app.processEvents()
    return code
