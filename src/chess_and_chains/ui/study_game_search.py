"""Shared native study-game search from the library and study workspaces.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import ttk

from glide_shell import modal_session

from ..application.commands import CommandContext, CommandId, CommandStatus
from ..storage import StorageError


class StudyGameSearchDialog:
    PAGE_SIZE = 30

    def __init__(self, app, parent, study_id: str | None = None):
        self.app = app
        self.t = app.t
        self.study_id = study_id
        self.query = None
        self.offset = 0
        self.results = {}
        self.window = modal_session.create_dialog(parent, self.t("study.search_games"),
                                                   background=app.theme.acetate)
        body = ttk.Frame(self.window, padding=10, style="Glide.TFrame")
        body.pack(fill="both", expand=True)
        body.rowconfigure(3, weight=1)
        body.columnconfigure(1, weight=1)
        self.fields = {
            name: tk.StringVar(self.window) for name in ("text", "tag_key", "tag_value", "result")
        }
        for index, (name, key) in enumerate((
            ("text", "study.search"), ("tag_key", "study.search_tag_key"),
            ("tag_value", "study.search_tag_value"), ("result", "study.search_result"),
        )):
            row, column = divmod(index, 2)
            column *= 2
            ttk.Label(body, text=self.t(key)).grid(row=row, column=column, padx=4, sticky="w")
            if name == "result":
                entry = ttk.Combobox(body, textvariable=self.fields[name], values=("", "1-0", "0-1", "1/2-1/2", "*"),
                                     state="readonly", width=12)
            else:
                entry = ttk.Entry(body, textvariable=self.fields[name], width=20)
            entry.grid(row=row, column=column + 1, sticky="ew", pady=2)
            entry.bind("<Return>", lambda _event: self.search())
            if name == "text":
                entry.focus_set()
        options = ttk.Frame(body)
        options.grid(row=2, column=0, columnspan=4, sticky="ew", pady=4)
        self.current = tk.BooleanVar(self.window, value=study_id is not None)
        self.archived = tk.BooleanVar(self.window)
        if study_id is not None:
            ttk.Checkbutton(options, text=self.t("study.search_current"), variable=self.current).pack(side="left")
        ttk.Checkbutton(options, text=self.t("library.include_archived"), variable=self.archived).pack(side="left")
        ttk.Button(options, text=self.t("study.search"), command=self.search).pack(side="right")

        self.tree = ttk.Treeview(body, columns=("study", "game"), show="headings", height=12, selectmode="browse")
        self.tree.heading("study", text=self.t("study.title"))
        self.tree.heading("game", text=self.t("library.games"))
        self.tree.grid(row=3, column=0, columnspan=4, sticky="nsew")
        self.tree.bind("<Return>", lambda _event: self._open())
        self.tree.bind("<Double-1>", lambda _event: self._open())

        footer = ttk.Frame(body)
        footer.grid(row=4, column=0, columnspan=4, sticky="ew", pady=4)
        self.prev = ttk.Button(footer, text=self.t("library.previous_page"), command=lambda: self.page(self.offset - self.PAGE_SIZE))
        self.prev.pack(side="left")
        self.next = ttk.Button(footer, text=self.t("library.next_page"), command=lambda: self.page(self.offset + self.PAGE_SIZE))
        self.next.pack(side="left", padx=4)
        ttk.Button(footer, text=self.t("library.open_selected"), command=self._open).pack(side="right")
        self.status = ttk.Label(body, wraplength=550)
        self.status.grid(row=5, column=0, columnspan=4, sticky="w")
        self.search()

    def search(self) -> None:
        values = {name: variable.get().strip() for name, variable in self.fields.items()}
        self.query = dict(study_id=self.study_id if self.current.get() else None, text=values["text"],
                          tag_key=values["tag_key"] or None, tag_value=values["tag_value"] or None,
                          result=values["result"] or None, include_archived=self.archived.get())
        self.page(0)

    def page(self, offset: int) -> None:
        if offset < 0:
            return
        self.tree.delete(*self.tree.get_children())
        self.results.clear()
        try:
            rows = self.app.db.studies.search_games(**self.query, limit=self.PAGE_SIZE + 1, offset=offset)
        except (StorageError, sqlite3.Error, ValueError) as error:
            self.prev.state(("disabled",))
            self.next.state(("disabled",))
            self.status.configure(text=self.t("library.error", error=error))
            return
        self.offset = offset
        for row in rows[:self.PAGE_SIZE]:
            self.results[row.game_id] = row
            tags = dict(row.tags)
            title = " · ".join(part for part in (tags.get("Event"), tags.get("White"), tags.get("Black"), row.result) if part)
            self.tree.insert("", "end", iid=row.game_id, values=(row.study_title, title))
        self.prev.state(("!disabled",) if offset else ("disabled",))
        self.next.state(("!disabled",) if len(rows) > self.PAGE_SIZE else ("disabled",))
        self.status.configure(text="")

    def _open(self) -> None:
        selected = self.tree.selection()
        row = self.results.get(selected[0]) if selected else None
        if row is None:
            return
        response = self.app.command_bus.dispatch(CommandId.STUDY_OPEN,
            CommandContext(entity_id=row.study_id, expected_revision=row.study_revision), {"game_id": row.game_id})
        if response.status is not CommandStatus.OK and self.window.winfo_exists():
            self.status.configure(text=self.t("study.search_stale"))


def open_study_game_search(app, parent, study_id: str | None = None) -> None:
    dialog = StudyGameSearchDialog(app, parent, study_id)
    modal_session.wait_modal(parent, dialog.window)
