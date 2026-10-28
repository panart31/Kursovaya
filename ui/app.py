"""Главное окно программы."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from postmachine.errors import PostMachineError
from postmachine.examples import EXAMPLES, example_titles, get_example
from postmachine.machine import PostMachine
from postmachine.program import Program, parse_program
from postmachine.tape import Tape

from . import theme
from .tape_view import TapeView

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
• вместо -> можно писать → или =>;
• вместо L и R можно писать Л и П;
• номер команды 0 означает останов;
• строки, начинающиеся с # или //, считаются комментариями.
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
        super().__init__()
        self.title("Машина Поста — интерпретатор")
        self.geometry("1240x820")
        self.minsize(1080, 720)
        self.configure(bg=theme.COLORS["bg"])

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

        self.example_var = tk.StringVar()
        self.speed_var = tk.IntVar(value=8)

        self._build_menu()
        self._build_layout()
        self._load_example(EXAMPLES[0])

    # ------------------------------------------------------------------ UI

    def _build_menu(self) -> None:
        menu = tk.Menu(self)

        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Открыть программу…", accelerator="Ctrl+O", command=self._open_program)
        file_menu.add_command(label="Сохранить программу…", accelerator="Ctrl+S", command=self._save_program)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.destroy)
        menu.add_cascade(label="Файл", menu=file_menu)

        run_menu = tk.Menu(menu, tearoff=0)
        run_menu.add_command(label="Выполнить / пауза", accelerator="F5", command=self._toggle_run)
        run_menu.add_command(label="Один шаг", accelerator="F6", command=self._make_step)
        run_menu.add_command(label="Сброс", accelerator="F7", command=self._reset)
        menu.add_cascade(label="Запуск", menu=run_menu)

        examples_menu = tk.Menu(menu, tearoff=0)
        for example in EXAMPLES:
            examples_menu.add_command(
                label=example.title,
                command=lambda key=example.key: self._load_example(get_example(key)),
            )
        menu.add_cascade(label="Примеры", menu=examples_menu)

        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="Синтаксис программ", command=self._show_syntax)
        help_menu.add_command(label="О программе", command=self._show_about)
        menu.add_cascade(label="Справка", menu=help_menu)

        self.config(menu=menu)

        self.bind("<Control-o>", lambda event: self._open_program())
        self.bind("<Control-s>", lambda event: self._save_program())
        self.bind("<F5>", lambda event: self._toggle_run())
        self.bind("<F6>", lambda event: self._make_step())
        self.bind("<F7>", lambda event: self._reset())

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=theme.COLORS["header"])
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        left = tk.Frame(header, bg=theme.COLORS["header"])
        left.grid(row=0, column=0, sticky="w", padx=18, pady=14)

        tk.Label(
            left,
            text="Машина Поста",
            bg=theme.COLORS["header"],
            fg=theme.COLORS["header_text"],
            font=theme.FONT_TITLE,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            left,
            text="интерпретатор с пошаговой визуализацией ленты",
            bg=theme.COLORS["header"],
            fg=theme.COLORS["header_muted"],
            font=theme.FONT_SUBTITLE,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        tk.Label(
            header,
            text="Теория алгоритмов · курсовая работа",
            bg=theme.COLORS["header"],
            fg=theme.COLORS["header_muted"],
            font=theme.FONT_SMALL,
        ).grid(row=0, column=1, sticky="e", padx=18)

    def _build_layout(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header()

        body = ttk.Frame(self, padding=(14, 12, 14, 6))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=0, minsize=380)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(3, weight=1)

        self._build_program_panel(left)
        self._build_tape_panel(right)
        self._build_controls(right)
        self._build_stats(right)
        self._build_log(right)

        footer = tk.Frame(self, bg="#e2e8f0")
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)
        self.status_bar = tk.Label(
            footer,
            text="Готово",
            bg="#e2e8f0",
            fg=theme.COLORS["text"],
            font=theme.FONT_SMALL,
            anchor="w",
            padx=16,
            pady=6,
        )
        self.status_bar.grid(row=0, column=0, sticky="ew")

        tk.Label(
            footer,
            text="F5 — пуск/пауза · F6 — шаг · F7 — сброс",
            bg="#e2e8f0",
            fg=theme.COLORS["muted"],
            font=theme.FONT_SMALL,
            padx=16,
            pady=6,
        ).grid(row=0, column=1, sticky="e")

    def _build_program_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Labelframe(parent, text=" Программа ")
        panel.grid(row=0, column=0, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(panel, style="Card.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 4))
        toolbar.columnconfigure(0, weight=1)

        self.example_box = ttk.Combobox(
            toolbar,
            textvariable=self.example_var,
            values=example_titles(),
            state="readonly",
        )
        self.example_box.grid(row=0, column=0, sticky="ew")
        self.example_box.bind("<<ComboboxSelected>>", self._on_example_selected)

        hint = ttk.Label(
            panel,
            text="Одна команда — одна строка. Комментарии начинаются с #",
            style="Muted.TLabel",
        )
        hint.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 4))

        editor_frame = ttk.Frame(panel, style="Card.TFrame")
        editor_frame.grid(row=2, column=0, sticky="nsew", padx=10)
        editor_frame.columnconfigure(0, weight=1)
        editor_frame.rowconfigure(0, weight=1)

        self.editor = tk.Text(
            editor_frame,
            wrap="word",
            font=theme.FONT_CODE,
            bg="#ffffff",
            fg=theme.COLORS["text"],
            insertbackground=theme.COLORS["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=theme.COLORS["border"],
            highlightcolor=theme.COLORS["accent"],
            padx=10,
            pady=8,
            spacing1=2,
            spacing3=2,
            undo=True,
            width=1,
            height=1,
        )
        self.editor.grid(row=0, column=0, sticky="nsew")
        self.editor.bind("<<Modified>>", self._on_editor_modified)

        scrollbar = ttk.Scrollbar(editor_frame, orient="vertical", command=self.editor.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.editor.configure(yscrollcommand=scrollbar.set)

        self.editor.tag_configure("errorline", background="#fee2e2")
        self.editor.tag_configure("current", background="#fef3c7")
        self.editor.tag_configure("comment", foreground=theme.COLORS["muted"])

        self.program_status = ttk.Label(panel, text="", style="Muted.TLabel")
        self.program_status.grid(row=3, column=0, sticky="w", padx=12, pady=(6, 2))

        buttons = ttk.Frame(panel, style="Card.TFrame")
        buttons.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))
        for index in range(3):
            buttons.columnconfigure(index, weight=1)

        ttk.Button(buttons, text="Проверить", style="Accent.TButton", command=self._validate_and_report).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(buttons, text="Открыть", command=self._open_program).grid(
            row=0, column=1, sticky="ew", padx=4
        )
        ttk.Button(buttons, text="Сохранить", command=self._save_program).grid(
            row=0, column=2, sticky="ew", padx=(4, 0)
        )

        tape_panel = ttk.Labelframe(parent, text=" Начальная лента ")
        tape_panel.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        tape_panel.columnconfigure(0, weight=1)

        self.tape_entry = ttk.Entry(tape_panel)
        self.tape_entry.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=8)
        self.tape_entry.bind("<Return>", lambda event: self._reset())
        self.tape_entry.bind("<KeyRelease>", self._on_tape_changed)

        ttk.Button(tape_panel, text="Загрузить", command=self._reset).grid(
            row=0, column=1, sticky="e", padx=(0, 10), pady=8
        )

        ttk.Label(
            tape_panel,
            text="Например: 1110111 или 0001. Черта | задаёт позицию каретки.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8))

    def _build_tape_panel(self, parent: ttk.Frame) -> None:
        panel = ttk.Labelframe(parent, text=" Лента ")
        panel.grid(row=0, column=0, sticky="ew")
        panel.columnconfigure(0, weight=1)

        self.tape_view = TapeView(panel)
        self.tape_view.grid(row=0, column=0, sticky="ew", padx=8, pady=8)

    def _build_controls(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        frame.columnconfigure(4, weight=1)

        ttk.Button(frame, text="Сброс", command=self._reset).grid(row=0, column=0, padx=(2, 6), pady=8)
        ttk.Button(frame, text="Шаг", command=self._make_step).grid(row=0, column=1, padx=6, pady=8)
        self.run_button = ttk.Button(frame, text="Выполнить", style="Accent.TButton", command=self._toggle_run)
        self.run_button.grid(row=0, column=2, padx=6, pady=8)

        ttk.Label(frame, text="Скорость", style="Card.TLabel").grid(row=0, column=3, padx=(18, 6))
        scale = ttk.Scale(
            frame,
            from_=1,
            to=10,
            orient="horizontal",
            variable=self.speed_var,
            command=self._on_speed_change,
        )
        scale.grid(row=0, column=4, sticky="ew", padx=(0, 10))
        self.speed_label = ttk.Label(frame, text="8", style="Card.TLabel", width=2)
        self.speed_label.grid(row=0, column=5, padx=(0, 8))

    def _on_speed_change(self, value) -> None:
        speed = max(1, min(10, int(float(value))))
        self.speed_var.set(speed)
        if hasattr(self, "speed_label"):
            self.speed_label.configure(text=str(speed))

    def _build_stats(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent, style="Card.TFrame")
        frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        for column in range(3):
            frame.columnconfigure(column, weight=1)

        self.state_value = self._stat_card(frame, 0, "СОСТОЯНИЕ", "Готова")
        self.command_value = self._stat_card(frame, 1, "КОМАНДА", "—")
        self.step_value = self._stat_card(frame, 2, "ШАГОВ", "0")

    def _stat_card(self, parent: ttk.Frame, column: int, title: str, value: str) -> tk.Label:
        card = tk.Frame(parent, bg="#ffffff", highlightthickness=1, highlightbackground=theme.COLORS["border"])
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 6, 0), pady=2)
        card.columnconfigure(0, weight=1)

        tk.Label(
            card,
            text=title,
            bg="#ffffff",
            fg=theme.COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=10, pady=(7, 0))

        label = tk.Label(
            card,
            text=value,
            bg="#ffffff",
            fg=theme.COLORS["text"],
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        )
        label.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 7))
        return label

    def _build_log(self, parent: ttk.Frame) -> None:
        panel = ttk.Labelframe(parent, text=" Журнал выполнения ")
        panel.grid(row=3, column=0, sticky="nsew", pady=(10, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)

        columns = ("step", "command", "action", "position")
        self.log = ttk.Treeview(panel, columns=columns, show="headings", height=8)
        self.log.heading("step", text="Шаг")
        self.log.heading("command", text="Команда")
        self.log.heading("action", text="Действие")
        self.log.heading("position", text="Позиция")
        self.log.column("step", width=54, anchor="center", stretch=False)
        self.log.column("command", width=110, anchor="center", stretch=False)
        self.log.column("action", width=330, anchor="w")
        self.log.column("position", width=70, anchor="center", stretch=False)
        self.log.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        self.log.tag_configure("odd", background="#f8fafc")

        scrollbar = ttk.Scrollbar(panel, orient="vertical", command=self.log.yview)
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)
        self.log.configure(yscrollcommand=scrollbar.set)

    # ------------------------------------------------------------- actions

    def _on_example_selected(self, event=None) -> None:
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
        self._set_editor_text(example.program)
        self.tape_entry.delete(0, "end")
        self.tape_entry.insert(0, example.tape)
        self._dirty = True
        self._machine = None
        self._clear_log()
        self._validate()
        self._ensure_machine()
        self._refresh_state()
        self.status_bar.configure(text=example.description, fg=theme.COLORS["text"])

    def _set_editor_text(self, text: str) -> None:
        self.editor.configure(state="normal")
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.edit_modified(False)

    def _on_editor_modified(self, event=None) -> None:
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self._dirty = True
        if self._validate_id is not None:
            self.after_cancel(self._validate_id)
        self._validate_id = self.after(450, self._validate)

    def _validate_and_report(self) -> None:
        program = self._validate()
        if program is None:
            return
        warnings = program.unreachable()
        if warnings:
            messagebox.showinfo(
                "Проверка программы",
                "Синтаксис в порядке, но есть недостижимые команды: "
                + ", ".join(str(label) for label in warnings),
            )
        else:
            messagebox.showinfo("Проверка программы", f"Ошибок нет. Команд в программе: {len(program)}.")

    def _validate(self) -> Program | None:
        self._validate_id = None
        text = self.editor.get("1.0", "end-1c")
        self.editor.tag_remove("errorline", "1.0", "end")
        self.editor.tag_remove("comment", "1.0", "end")

        for number, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith(("#", "//")):
                self.editor.tag_add("comment", f"{number}.0", f"{number}.end")

        try:
            program = parse_program(text)
        except PostMachineError as error:
            self._program = None
            self._has_error = True
            self.program_status.configure(text=f"✗ {error}", foreground=theme.COLORS["error"])
            line = getattr(error, "line", None)
            if line:
                self.editor.tag_add("errorline", f"{line}.0", f"{line}.end")
            self._dirty = True
            return None

        self._program = program
        self._has_error = False
        warnings = program.unreachable()
        text_status = f"✓ Программа корректна · команд: {len(program)}"
        color = theme.COLORS["success"]
        if warnings:
            text_status += " · недостижимы: " + ", ".join(map(str, warnings))
            color = theme.COLORS["warning"]
        self.program_status.configure(text=text_status, foreground=color)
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
            messagebox.showerror("Ошибка ленты", str(error))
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

        delay, batch = SPEEDS.get(self.speed_var.get(), SPEEDS[8])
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

    def _on_tape_changed(self, event=None) -> None:
        self._dirty = True

    def _reset(self) -> None:
        self._pause()
        self._machine = None
        self._dirty = True
        self._clear_log()
        machine = self._ensure_machine()
        if machine is not None:
            self._refresh_state()
            self.status_bar.configure(text="Машина возвращена в начальное состояние.", fg=theme.COLORS["text"])
        else:
            self._refresh_state()
            self.status_bar.configure(text="Сначала исправьте ошибки в программе.", fg=theme.COLORS["error"])

    def _finish(self) -> None:
        self._pause()
        machine = self._machine
        if machine is None:
            return
        if machine.error:
            text = f"Ошибка: {machine.error}"
            color = theme.COLORS["error"]
        elif machine.halted and machine.reason.startswith("Превышен лимит"):
            text = f"Остановка по лимиту шагов: {machine.steps}"
            color = theme.COLORS["warning"]
        else:
            text = f"Машина остановлена. Выполнено шагов: {machine.steps}."
            color = theme.COLORS["success"]
        self.status_bar.configure(text=text, fg=color)
        self._refresh_state()

    def _refresh_state(self) -> None:
        machine = self._machine
        if machine is None:
            if self._has_error:
                self.state_value.configure(text="Ошибка", fg=theme.COLORS["error"])
            else:
                self.state_value.configure(text="Готова", fg=theme.COLORS["text"])
            self.command_value.configure(text="—")
            self.step_value.configure(text="0")
            self.tape_view.show(None)
            return

        self.state_value.configure(text=machine.status)
        if machine.halted:
            self.command_value.configure(text="—")
        else:
            command = machine.program.get(machine.pc)
            if command is None:
                self.command_value.configure(text="—")
            else:
                self.command_value.configure(text=f"{command.label} · {command.source_text()}")
        self.step_value.configure(text=str(machine.steps))
        self.tape_view.show(machine.tape)
        self._highlight_current_line()

        if machine.halted:
            color = theme.COLORS["error"] if machine.error else theme.COLORS["text"]
            self.state_value.configure(fg=color)
        else:
            self.state_value.configure(fg=theme.COLORS["text"])

    def _highlight_current_line(self) -> None:
        self.editor.tag_remove("current", "1.0", "end")
        machine = self._machine
        if machine is None or machine.halted:
            return
        line = machine.program.line_of(machine.pc)
        if line:
            self.editor.tag_add("current", f"{line}.0", f"{line}.end")

    def _append_log(self, entry) -> None:
        tag = "odd" if entry.step % 2 == 0 else ""
        self.log.insert(
            "",
            "end",
            values=(entry.step, entry.command, entry.action, entry.head),
            tags=(tag,),
        )
        self._log_count += 1
        while self._log_count > 3000:
            first = self.log.get_children()[0]
            self.log.delete(first)
            self._log_count -= 1
        children = self.log.get_children()
        if children:
            self.log.see(children[-1])

    def _clear_log(self) -> None:
        for item in self.log.get_children():
            self.log.delete(item)
        self._log_count = 0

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
            messagebox.showerror("Ошибка чтения", str(error))
            return
        self._set_editor_text(text)
        self._dirty = True
        self._machine = None
        self._clear_log()
        self._validate()
        self._ensure_machine()
        self._refresh_state()
        self.status_bar.configure(text=f"Открыт файл: {path}", fg=theme.COLORS["text"])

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
                file.write(self.editor.get("1.0", "end-1c"))
        except OSError as error:
            messagebox.showerror("Ошибка записи", str(error))
            return
        self.status_bar.configure(text=f"Программа сохранена: {path}", fg=theme.COLORS["text"])

    def _show_syntax(self) -> None:
        messagebox.showinfo("Синтаксис программ", SYNTAX_HELP)

    def _show_about(self) -> None:
        messagebox.showinfo("О программе", ABOUT_TEXT)


def run() -> int:
    """Запускает приложение."""
    app = PostMachineApp()
    app.mainloop()
    return 0
