"""Главное окно программы."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from postmachine.errors import PostMachineError
from postmachine.examples import EXAMPLES, example_titles, get_example
from postmachine.machine import PostMachine
from postmachine.program import Program, parse_program
from postmachine.tape import Tape

from . import chrome, theme
from .editor import CodeEditor
from .tape_view import TapeView
from .theme import COLORS, FONT_SMALL, FONT_TINY, mix, rounded_rect
from .widgets import Button, Legend, SectionTitle, Slider, StatCard

SPEEDS = {
    1: (650, 1),
    2: (420, 1),
    3: (280, 1),
    4: (180, 1),
    5: (120, 1),
    6: (80, 1),
    7: (50, 1),
    8: (30, 4),
    9: (20, 12),
    10: (12, 40),
}

SYNTAX_HELP = """\
Программа состоит из пронумерованных строк:

1. 1 -> 2      записать 1 и перейти к команде 2
2. 0 -> 3      записать 0 (стереть) и перейти к 3
3. L -> 1      сдвинуть каретку влево и перейти к 1
4. R -> 1      сдвинуть каретку вправо и перейти к 1
5. ? -> 3, 6   если в ячейке 1 — к 3, иначе к 6
6. !           остановить машину

Дополнительно:
- вместо -> можно писать стрелку или =>;
- вместо L и R можно писать Л и П;
- номер команды 0 означает останов;
- строки, начинающиеся с # или //, считаются комментариями.
"""

ABOUT_TEXT = """\
Машина Поста — интерпретатор с пошаговой визуализацией.

Курсовая работа по дисциплине «Теория алгоритмов».
Студент: Панов Артём Андреевич, группа Б.ПИН.РИС-24.06.

Программа показывает ленту, положение каретки и журнал выполнения.
Написана на Python 3 с использованием библиотеки Tkinter.
"""


class PostMachineApp(tk.Tk):
    """Окно приложения и вся логика взаимодействия с пользователем."""

    def __init__(self):
        chrome.enable_dpi_awareness()
        super().__init__()
        self.title("Машина Поста — интерпретатор")
        self.minsize(1080, 700)
        self.configure(bg=COLORS["bg"])

        # окно рисуется без стандартной рамки, заголовок свой
        self.borderless = chrome.IS_WINDOWS
        if self.borderless:
            self.overrideredirect(True)

        self.is_maximized = False
        self._normal_geometry = ""

        theme.apply_theme(self)

        self._machine: PostMachine | None = None
        self._program: Program | None = None
        self._dirty = True
        self._running = False
        self._after_id: str | None = None
        self._validate_id: str | None = None
        self._max_steps = 100_000
        self._log_count = 0
        self._has_error = False
        self._speed = 8

        self.example_var = tk.StringVar()

        self._build()
        self._setup_window()
        self._load_example(EXAMPLES[0])

        if self.borderless:
            self.after(30, self._enable_taskbar)

    # ---------------------------------------------------------- окно

    def _setup_window(self) -> None:
        """Ставит окно по центру экрана и готовит ручки для растягивания."""
        width, height = 1440, 910
        area = chrome.work_area()
        if area:
            left, top, area_w, area_h = area
            width = min(width, area_w - 80)
            height = min(height, area_h - 90)
            x = left + (area_w - width) // 2
            # прижимаем к верху: внизу справа у Windows висит водяной знак активации
            y = top + 16
            self.geometry(f"{width}x{height}+{x}+{y}")
        else:
            self.geometry(f"{width}x{height}")

        self._normal_geometry = self.geometry()
        self._install_resizer()

        self.bind("<Alt-F4>", lambda _e: self.close())

    def _install_resizer(self) -> None:
        self.resizer = chrome.WindowResizer(self, 1080, 700)
        self.resizer.lift()

    def _enable_taskbar(self) -> None:
        chrome.show_in_taskbar(self)
        if hasattr(self, "resizer"):
            self.resizer.lift()

    def toggle_maximize(self) -> None:
        """Разворачивает окно на весь экран и возвращает обратно."""
        if self.is_maximized:
            self.geometry(self._normal_geometry)
            self.is_maximized = False
            if hasattr(self, "title_bar"):
                self.title_bar.max_button.set_kind("max")
        else:
            self._normal_geometry = self.geometry()
            area = chrome.work_area()
            if area:
                left, top, area_w, area_h = area
                self.geometry(f"{area_w}x{area_h}+{left}+{top}")
            else:
                self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
            self.is_maximized = True
            if hasattr(self, "title_bar"):
                self.title_bar.max_button.set_kind("restore")
        if hasattr(self, "resizer"):
            self.after(60, self.resizer.lift)

    def minimize(self) -> None:
        """Свёртывает окно, временно возвращая системную рамку."""
        if not self.borderless:
            self.iconify()
            return
        # системная рамка на время свёртывания добавляет окну поля,
        # поэтому размер запоминаем и возвращаем обратно
        self._geometry_before_minimize = self.geometry()
        self.overrideredirect(False)
        self.iconify()
        self.bind("<Map>", self._after_restore)

    def _after_restore(self, _event=None) -> None:
        self.unbind("<Map>")
        self.overrideredirect(True)
        if not self.is_maximized and getattr(self, "_geometry_before_minimize", ""):
            self.geometry(self._geometry_before_minimize)
        self.after(30, self._enable_taskbar)

    def close(self) -> None:
        self.destroy()

    # -------------------------------------------------------------- горячие клавиши

    def _bind_hotkeys(self) -> None:
        self.bind("<Control-o>", lambda _e: self._open_program())
        self.bind("<Control-s>", lambda _e: self._save_program())
        self.bind("<F5>", lambda _e: self._toggle_run())
        self.bind("<F6>", lambda _e: self._make_step())
        self.bind("<F7>", lambda _e: self._reset())

    # ------------------------------------------------------------------ сборка

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.title_bar = chrome.TitleBar(
            self,
            self,
            "Машина Поста",
            "интерпретатор с пошаговой визуализацией ленты",
        )
        self.title_bar.grid(row=0, column=0, sticky="ew")
        self._draw_logo(self.title_bar.logo)

        self.title_bar.add_button("Тема", self._toggle_theme)
        self.title_bar.add_button("Синтаксис", self._show_syntax)
        self.title_bar.add_button("О программе", self._show_about)

        self._build_body()
        self._build_footer()
        self._bind_hotkeys()

    @staticmethod
    def _draw_logo(canvas: tk.Canvas) -> None:
        """Маленькая картинка ленты рядом с названием программы."""
        for index, value in enumerate((1, 0, 1)):
            x = 4 + index * 19
            fill = COLORS["accent_soft"] if value else COLORS["surface_alt"]
            text = COLORS["accent"] if value else COLORS["muted"]
            rounded_rect(canvas, x, 13, x + 15, 33, 4, fill=fill, outline=COLORS["border"], width=1)
            canvas.create_text(x + 7.5, 23, text=str(value), fill=text, font=("Consolas", 10, "bold"))
        canvas.create_polygon(31, 9, 27, 2, 35, 2, fill=COLORS["accent"], outline="")

    def _build_body(self) -> None:
        body = tk.Frame(self, bg=COLORS["bg"])
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=(14, 12))
        body.columnconfigure(0, weight=0, minsize=402)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = tk.Frame(body, bg=COLORS["bg"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(2, weight=1)

        right = tk.Frame(body, bg=COLORS["bg"])
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(6, weight=1)

        self._build_program_panel(left)
        self._build_tape_panel(right)
        self._build_controls(right)
        self._build_stats(right)
        self._build_log(right)

    def _build_program_panel(self, parent: tk.Frame) -> None:
        SectionTitle(parent, "Программа").grid(row=0, column=0, sticky="ew")

        self.example_box = ttk.Combobox(
            parent,
            textvariable=self.example_var,
            values=example_titles(),
            state="readonly",
        )
        self.example_box.grid(row=1, column=0, sticky="ew", pady=(9, 9))
        self.example_box.bind("<<ComboboxSelected>>", self._on_example_selected)

        wrap = tk.Frame(parent, bg=COLORS["border"], padx=1, pady=1)
        wrap.grid(row=2, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=1)

        self.editor = CodeEditor(wrap, on_change=self._on_editor_modified)
        self.editor.grid(row=0, column=0, sticky="nsew")

        self.validation = Legend(parent, "")
        self.validation.grid(row=3, column=0, sticky="ew", pady=(7, 9))

        buttons = tk.Frame(parent, bg=COLORS["bg"])
        buttons.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        for column in range(3):
            buttons.columnconfigure(column, weight=1)

        Button(buttons, text="Проверить", variant="primary", command=self._validate_and_report).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        Button(buttons, text="Открыть", command=self._open_program).grid(
            row=0, column=1, sticky="ew", padx=5
        )
        Button(buttons, text="Сохранить", command=self._save_program).grid(
            row=0, column=2, sticky="ew", padx=(5, 0)
        )

        SectionTitle(parent, "Начальная лента").grid(row=5, column=0, sticky="ew", pady=(0, 9))

        tape_row = tk.Frame(parent, bg=COLORS["bg"])
        tape_row.grid(row=6, column=0, sticky="ew")
        tape_row.columnconfigure(0, weight=1)

        self.tape_entry = ttk.Entry(tape_row, font=("Consolas", 11))
        self.tape_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.tape_entry.bind("<Return>", lambda _e: self._reset())
        self.tape_entry.bind("<KeyRelease>", self._on_tape_changed)

        Button(tape_row, text="Загрузить", command=self._reset).grid(row=0, column=1)

        Legend(parent, "Например: 1110111 или 0001. Черта | задаёт позицию каретки.").grid(
            row=7, column=0, sticky="ew", pady=(7, 0)
        )

    def _build_tape_panel(self, parent: tk.Frame) -> None:
        SectionTitle(parent, "Лента").grid(row=0, column=0, sticky="ew")

        card = tk.Frame(parent, bg=COLORS["border"], padx=1, pady=1)
        card.grid(row=1, column=0, sticky="ew", pady=(9, 0))
        card.columnconfigure(0, weight=1)

        self.tape_view = TapeView(card)
        self.tape_view.grid(row=0, column=0, sticky="ew")

    def _build_controls(self, parent: tk.Frame) -> None:
        bar = tk.Frame(parent, bg=COLORS["bg"])
        bar.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        bar.columnconfigure(3, weight=1)

        Button(bar, text="Сброс", height=36, command=self._reset).grid(row=0, column=0, padx=(0, 6))
        Button(bar, text="Шаг", height=36, command=self._make_step).grid(row=0, column=1, padx=6)

        self.run_button = Button(
            bar,
            text="Выполнить",
            variant="primary",
            height=36,
            padx=24,
            command=self._toggle_run,
        )
        self.run_button.grid(row=0, column=2, padx=(6, 0))

        tk.Label(
            bar,
            text="Скорость",
            bg=COLORS["bg"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
        ).grid(row=0, column=4, padx=(26, 12))

        self.speed_slider = Slider(bar, 1, 10, self._speed, width=180, command=self._on_speed_change)
        self.speed_slider.grid(row=0, column=5)

        self.speed_label = tk.Label(
            bar,
            text=str(self._speed),
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 11),
            width=2,
        )
        self.speed_label.grid(row=0, column=6, padx=(10, 0))

    def _on_speed_change(self, value: int) -> None:
        self._speed = max(1, min(10, int(value)))
        if hasattr(self, "speed_label"):
            self.speed_label.configure(text=str(self._speed))

    def _build_stats(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=COLORS["bg"])
        frame.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        for column in range(3):
            frame.columnconfigure(column, weight=1)

        self.state_card = StatCard(frame, "СОСТОЯНИЕ", "Готова")
        self.state_card.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.command_card = StatCard(frame, "КОМАНДА", "—")
        self.command_card.grid(row=0, column=1, sticky="ew", padx=6)

        self.step_card = StatCard(frame, "ШАГОВ", "0")
        self.step_card.grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _build_log(self, parent: tk.Frame) -> None:
        SectionTitle(parent, "Журнал выполнения").grid(row=5, column=0, sticky="ew", pady=(14, 0))

        card = tk.Frame(parent, bg=COLORS["border"], padx=1, pady=1)
        card.grid(row=6, column=0, sticky="nsew", pady=(9, 0))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        columns = ("step", "command", "action", "position")
        self.log = ttk.Treeview(card, columns=columns, show="headings", height=8)
        self.log.heading("step", text="ШАГ")
        self.log.heading("command", text="КОМАНДА")
        self.log.heading("action", text="ДЕЙСТВИЕ")
        self.log.heading("position", text="ПОЗИЦИЯ")
        self.log.column("step", width=64, minwidth=64, anchor="center", stretch=False)
        self.log.column("command", width=124, minwidth=124, anchor="center", stretch=False)
        self.log.column("action", width=340, minwidth=200, anchor="w")
        self.log.column("position", width=104, minwidth=104, anchor="center", stretch=False)
        self.log.grid(row=0, column=0, sticky="nsew")

        self._log_hint = tk.Label(
            card,
            text="Журнал пуст — нажмите «Выполнить» или «Шаг»",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
        )
        self._log_hint.place(relx=0.5, rely=0.42, anchor="center")
        self._log_hint.lift()

        scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.log.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scrollbar.set)

        self.log.tag_configure("odd", background=COLORS["stripe"])
        self.log.tag_configure("fresh", background=COLORS["surface"])

    def _build_footer(self) -> None:
        footer = tk.Frame(self, bg=COLORS["surface"])
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        tk.Frame(footer, height=1, bg=COLORS["border"]).grid(row=0, column=0, columnspan=2, sticky="ew")

        self.status_bar = tk.Label(
            footer,
            text="Готово",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONT_SMALL,
            anchor="w",
        )
        self.status_bar.grid(row=1, column=0, sticky="ew", padx=18, pady=9)

        tk.Label(
            footer,
            text="F5 — пуск/пауза · F6 — шаг · F7 — сброс",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=FONT_TINY,
        ).grid(row=1, column=1, sticky="e", padx=18, pady=9)

    # ------------------------------------------------------------ тема

    def _toggle_theme(self) -> None:
        """Переключает тёмную и светлую тему, сохраняя программу и ленту."""
        text = self.editor.get_text()
        tape = self.tape_entry.get()
        example = self.example_var.get()

        theme.toggle_theme()
        self.configure(bg=COLORS["bg"])
        theme.apply_theme(self)

        self._destroy_ui()
        self._build()
        self._install_resizer()

        self.example_var.set(example)
        self.editor.set_text(text)
        self.tape_entry.delete(0, "end")
        self.tape_entry.insert(0, tape)

        self._running = False
        self._cancel_timer()
        self._machine = None
        self._dirty = True
        self._clear_log()
        self._validate()
        self._ensure_machine()
        self._refresh_state()
        self._set_status("Тема переключена. Машина сброшена в начальное состояние.")

    def _destroy_ui(self) -> None:
        for child in self.winfo_children():
            child.destroy()

    def _set_status(self, text: str, color: str | None = None) -> None:
        self.status_bar.configure(text=text, fg=color or COLORS["muted"])

    # ------------------------------------------------------------- действия

    def _on_example_selected(self, _event=None) -> None:
        title = self.example_var.get()
        for example in EXAMPLES:
            if example.title == title:
                self._load_example(example)
                return

    def _load_example(self, example) -> None:
        self._running = False
        self._cancel_timer()
        self.example_var.set(example.title)
        self._max_steps = example.max_steps
        self.editor.set_text(example.program)
        self.tape_entry.delete(0, "end")
        self.tape_entry.insert(0, example.tape)
        self._dirty = True
        self._machine = None
        self._clear_log()
        self._validate()
        self._ensure_machine()
        self._refresh_state()
        self._set_status(example.description)

    def _on_editor_modified(self) -> None:
        self._dirty = True
        if self._validate_id is not None:
            self.after_cancel(self._validate_id)
        self._validate_id = self.after(450, self._validate)

    def _validate_and_report(self) -> None:
        program = self._validate()
        if program is None:
            messagebox.showerror("Проверка программы", "В программе есть ошибки.", parent=self)
            return
        warnings = program.unreachable()
        if warnings:
            messagebox.showinfo(
                "Проверка программы",
                "Синтаксис в порядке, но есть недостижимые команды: "
                + ", ".join(str(label) for label in warnings),
                parent=self,
            )
        else:
            messagebox.showinfo(
                "Проверка программы",
                f"Ошибок нет. Команд в программе: {len(program)}.",
                parent=self,
            )

    def _validate(self) -> Program | None:
        self._validate_id = None
        text = self.editor.get_text()

        try:
            program = parse_program(text)
        except PostMachineError as error:
            self._program = None
            self._has_error = True
            self.validation.set(f"Ошибка: {error}", COLORS["error"])
            self.editor.set_error_line(getattr(error, "line", None))
            self._dirty = True
            return None

        self._program = program
        self._has_error = False
        self.editor.set_error_line(None)

        warnings = program.unreachable()
        message = f"Программа корректна · команд: {len(program)}"
        color = COLORS["success"]
        if warnings:
            message += " · недостижимы: " + ", ".join(map(str, warnings))
            color = COLORS["warning"]
        self.validation.set(message, color)
        return program

    def _ensure_machine(self) -> PostMachine | None:
        if self._machine is not None and not self._dirty:
            return self._machine

        program = self._validate()
        if program is None:
            return None

        try:
            tape = Tape.from_string(self.tape_entry.get())
        except PostMachineError as error:
            messagebox.showerror("Ошибка ленты", str(error), parent=self)
            return None

        self._machine = PostMachine(program, tape, self._max_steps)
        self._dirty = False
        self._clear_log()
        self._refresh_state()
        return self._machine

    def _make_step(self) -> None:
        if self._running:
            self._pause()
            return
        machine = self._ensure_machine()
        if machine is None:
            return
        entry = machine.step()
        if entry is not None:
            self._append_log(entry)
        self._refresh_state()
        if machine.halted:
            self._finish()

    def _toggle_run(self) -> None:
        if self._running:
            self._pause()
            return

        machine = self._ensure_machine()
        if machine is None:
            return
        if machine.halted:
            self._reset()
            machine = self._ensure_machine()
            if machine is None:
                return

        self._running = True
        self.run_button.configure(text="Пауза")
        self._tick()

    def _pause(self) -> None:
        self._running = False
        self._cancel_timer()
        self.run_button.configure(text="Выполнить")

    def _cancel_timer(self) -> None:
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _tick(self) -> None:
        if not self._running:
            return
        machine = self._machine
        if machine is None:
            self._pause()
            return

        delay, batch = SPEEDS.get(self._speed, SPEEDS[8])
        for _ in range(batch):
            if machine.halted:
                break
            entry = machine.step()
            if entry is None:
                break
            self._append_log(entry)

        self._refresh_state()
        if machine.halted:
            self._finish()
            return

        self._after_id = self.after(delay, self._tick)

    def _on_tape_changed(self, _event=None) -> None:
        self._dirty = True

    def _reset(self) -> None:
        self._pause()
        self._machine = None
        self._dirty = True
        self._clear_log()
        machine = self._ensure_machine()
        if machine is not None:
            self._refresh_state()
            self._set_status("Машина возвращена в начальное состояние.")
        else:
            self._refresh_state()
            self._set_status("Сначала исправьте ошибки в программе.", COLORS["error"])

    def _finish(self) -> None:
        self._pause()
        machine = self._machine
        if machine is None:
            return
        if machine.error:
            text = f"Ошибка: {machine.error}"
            color = COLORS["error"]
        elif machine.halted and machine.reason.startswith("Превышен лимит"):
            text = f"Остановка по лимиту шагов: {machine.steps}"
            color = COLORS["warning"]
        else:
            text = f"Машина остановлена. Выполнено шагов: {machine.steps}."
            color = COLORS["success"]
        self._set_status(text, color)
        self._refresh_state()

    def _refresh_state(self) -> None:
        machine = self._machine
        if machine is None:
            if self._has_error:
                self.state_card.set("Ошибка", COLORS["error"])
            else:
                self.state_card.set("Готова", COLORS["text"])
            self.command_card.set("—", COLORS["muted"])
            self.step_card.set("0", COLORS["text"])
            # даже если в программе ошибка, ленту показать можно — она уже задана
            try:
                self.tape_view.show(Tape.from_string(self.tape_entry.get()))
            except PostMachineError:
                self.tape_view.show(None)
            return

        self.state_card.set(machine.status, COLORS["error"] if machine.error else COLORS["text"])

        if machine.halted:
            self.command_card.set("—", COLORS["muted"])
        else:
            command = machine.program.get(machine.pc)
            if command is None:
                self.command_card.set("—", COLORS["muted"])
            else:
                self.command_card.set(f"{command.label} · {command.source_text()}", COLORS["text"])

        self.step_card.set(str(machine.steps), COLORS["text"])
        self.tape_view.show(machine.tape)

        line = None if machine.halted else machine.program.line_of(machine.pc)
        self.editor.set_active_line(line)

    def _append_log(self, entry) -> None:
        if getattr(self, "_log_hint", None) is not None:
            self._log_hint.place_forget()
        stripe = "odd" if entry.step % 2 == 0 else ""
        item = self.log.insert(
            "",
            "end",
            values=(entry.step, entry.command, entry.action, entry.head),
            tags=(stripe,),
        )
        self._log_count += 1
        while self._log_count > 3000:
            first = self.log.get_children()[0]
            self.log.delete(first)
            self._log_count -= 1

        children = self.log.get_children()
        if children:
            self.log.see(children[-1])

        delay = SPEEDS.get(self._speed, SPEEDS[8])[0]
        if delay >= 100:
            self._flash_row(item, stripe)

    def _flash_row(self, item: str, stripe: str) -> None:
        """Подсвечивает свежую строку журнала и плавно гасит подсветку."""
        if not self.log.exists(item):
            return
        self.log.item(item, tags=(stripe, "fresh"))
        progress = [0.0]

        def tick() -> None:
            if not self.log.exists(item):
                return
            progress[0] += 0.18
            if progress[0] >= 1.0:
                self.log.item(item, tags=(stripe,))
                self.log.tag_configure("fresh", background=COLORS["surface"])
                return
            color = mix(COLORS["accent_soft"], COLORS["surface"], progress[0])
            self.log.tag_configure("fresh", background=color)
            self.after(28, tick)

        tick()

    def _clear_log(self) -> None:
        for item in self.log.get_children():
            self.log.delete(item)
        self._log_count = 0
        hint = getattr(self, "_log_hint", None)
        if hint is not None:
            hint.place(relx=0.5, rely=0.42, anchor="center")
            hint.lift()

    # ------------------------------------------------------------ файлы

    def _open_program(self) -> None:
        path = filedialog.askopenfilename(
            title="Открыть программу",
            filetypes=[("Программа машины Поста", "*.pm *.txt"), ("Все файлы", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                text = file.read()
        except OSError as error:
            messagebox.showerror("Ошибка чтения", str(error), parent=self)
            return
        self.editor.set_text(text)
        self._dirty = True
        self._machine = None
        self._clear_log()
        self._validate()
        self._ensure_machine()
        self._refresh_state()
        self._set_status(f"Открыт файл: {path}")

    def _save_program(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Сохранить программу",
            defaultextension=".pm",
            filetypes=[("Программа машины Поста", "*.pm"), ("Текстовый файл", "*.txt")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(self.editor.get_text())
        except OSError as error:
            messagebox.showerror("Ошибка записи", str(error), parent=self)
            return
        self._set_status(f"Программа сохранена: {path}")

    def _show_syntax(self) -> None:
        messagebox.showinfo("Синтаксис программ", SYNTAX_HELP, parent=self)

    def _show_about(self) -> None:
        messagebox.showinfo("О программе", ABOUT_TEXT, parent=self)


def run() -> int:
    """Запускает приложение."""
    app = PostMachineApp()
    app.mainloop()
    return 0
