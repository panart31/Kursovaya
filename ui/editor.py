"""Редактор программы с нумерацией строк и подсветкой синтаксиса."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk

from .theme import COLORS, FONT_CODE, FONT_MONO

COMMAND_RE = re.compile(r"^\s*(\d+)\s*[.)]?\s*(.*)$")
ARROW_RE = re.compile(r"(->|→|=>)")
OPERATOR_RE = re.compile(r"^[01LRЛП?!]")
RULE_RE = re.compile(r"[─\-]{3,}")


class CodeEditor(tk.Frame):
    """Поле ввода программы сбоку от которого идут номера строк."""

    def __init__(self, master, on_change=None):
        super().__init__(master, bg=COLORS["editor_bg"], highlightthickness=0, bd=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._on_change = on_change
        self._active_line = None
        self._error_line = None
        self._redraw_job = None
        self._highlight_job = None

        self.gutter = tk.Canvas(
            self,
            width=46,
            bg=COLORS["editor_bg"],
            highlightthickness=0,
            bd=0,
        )
        self.gutter.grid(row=0, column=0, sticky="ns")

        self.text = tk.Text(
            self,
            wrap="none",
            font=FONT_CODE,
            bg=COLORS["editor_bg"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            insertwidth=2,
            selectbackground=COLORS["accent_soft"],
            selectforeground=COLORS["text"],
            relief="flat",
            highlightthickness=0,
            bd=0,
            padx=10,
            pady=8,
            spacing1=3,
            spacing3=3,
            undo=True,
            width=1,
            height=1,
        )
        self.text.grid(row=0, column=1, sticky="nsew")

        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self._yview)
        self.scroll.grid(row=0, column=2, sticky="ns")
        self.text.configure(yscrollcommand=self._on_scroll)

        self._configure_tags()

        self.text.bind("<<Modified>>", self._on_modified)
        self.text.bind("<KeyRelease>", lambda _e: self._queue_gutter())
        self.text.bind("<Configure>", lambda _e: self._queue_gutter())
        self.text.bind("<ButtonRelease-1>", lambda _e: self._queue_gutter())
        self.text.bind("<MouseWheel>", lambda _e: self._queue_gutter())

    # ------------------------------------------------------------ теги

    def _configure_tags(self) -> None:
        self.text.tag_configure("label", foreground=COLORS["muted"])
        self.text.tag_configure("op", foreground=COLORS["accent"])
        self.text.tag_configure("arrow", foreground=COLORS["muted"])
        self.text.tag_configure("target", foreground=COLORS["cell_one_text"])
        self.text.tag_configure("comment", foreground=COLORS["muted"])
        self.text.tag_configure("active", background=COLORS["accent_soft"])
        self.text.tag_configure("error", background=COLORS["error_soft"])

    # ------------------------------------------------------------ API

    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set_text(self, text: str) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.edit_modified(False)
        self._active_line = None
        self._error_line = None
        self.highlight()
        self._queue_gutter()

    def set_active_line(self, line: int | None) -> None:
        """Подсвечивает строку, которую машина выполняет сейчас."""
        if line == self._active_line:
            return
        self.text.tag_remove("active", "1.0", "end")
        self._active_line = line
        if line:
            self.text.tag_add("active", f"{line}.0", f"{line}.end+1c")
        self._queue_gutter()

    def set_error_line(self, line: int | None) -> None:
        self.text.tag_remove("error", "1.0", "end")
        self._error_line = line
        if line:
            self.text.tag_add("error", f"{line}.0", f"{line}.end+1c")
        self._queue_gutter()

    # ------------------------------------------------------------ подсветка

    def highlight(self) -> None:
        self._highlight_job = None
        for tag in ("label", "op", "arrow", "target", "comment"):
            self.text.tag_remove(tag, "1.0", "end")

        content = self.get_text()
        for number, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith(("#", "//")):
                self.text.tag_add("comment", f"{number}.0", f"{number}.end")
                continue
            if RULE_RE.match(stripped):
                self.text.tag_add("comment", f"{number}.0", f"{number}.end")
                continue

            match = COMMAND_RE.match(line)
            if not match:
                continue

            label, body = match.groups()
            self.text.tag_add("label", f"{number}.0", f"{number}.{len(label)}")

            offset = match.start(2)
            operator = OPERATOR_RE.match(body)
            if operator:
                start = offset
                self.text.tag_add("op", f"{number}.{start}", f"{number}.{start + 1}")

            arrow = ARROW_RE.search(line)
            if arrow:
                self.text.tag_add("arrow", f"{number}.{arrow.start()}", f"{number}.{arrow.end()}")
                for chunk in re.finditer(r"\d+", line[arrow.end():]):
                    start = arrow.end() + chunk.start()
                    self.text.tag_add("target", f"{number}.{start}", f"{number}.{start + len(chunk.group())}")

        self._raise_overlays()

    def _raise_overlays(self) -> None:
        if self._active_line:
            self.text.tag_raise("active")
        if self._error_line:
            self.text.tag_raise("error")

    def _on_modified(self, _event=None) -> None:
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if self._highlight_job is not None:
            self.after_cancel(self._highlight_job)
        self._highlight_job = self.after(120, self.highlight)
        self._queue_gutter()
        if self._on_change is not None:
            self._on_change()

    # ------------------------------------------------------------ номера строк

    def _on_scroll(self, first, last) -> None:
        self.scroll.set(first, last)
        self._queue_gutter()

    def _yview(self, *args) -> None:
        self.text.yview(*args)
        self._queue_gutter()

    def _queue_gutter(self) -> None:
        if self._redraw_job is not None:
            self.after_cancel(self._redraw_job)
        self._redraw_job = self.after(20, self._redraw_gutter)

    def _redraw_gutter(self) -> None:
        self._redraw_job = None
        canvas = self.gutter
        canvas.delete("all")

        total = int(self.text.index("end-1c").split(".")[0])
        color = COLORS["muted"]

        for line in range(1, total + 1):
            info = self.text.dlineinfo(f"{line}.0")
            if not info:
                continue
            _x, y, _width, height, _baseline = info

            if line == self._error_line:
                fill = COLORS["error"]
            elif line == self._active_line:
                fill = COLORS["accent"]
            else:
                fill = color

            canvas.create_text(
                36,
                y + height / 2,
                text=str(line),
                anchor="e",
                fill=fill,
                font=FONT_MONO,
            )

            if line == self._active_line:
                canvas.create_rectangle(6, y + 3, 9, y + height - 3, fill=COLORS["accent"], outline="")
            elif line == self._error_line:
                canvas.create_rectangle(6, y + 3, 9, y + height - 3, fill=COLORS["error"], outline="")
