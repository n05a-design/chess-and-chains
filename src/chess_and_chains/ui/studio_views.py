"""Workspace hosts for the existing opening, endgame, and position tools.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import sqlite3
from tkinter import ttk

from ..application.navigation import WorkspaceArea
from ..chess import ChessGame
from ..storage import StorageError
from .endgame_dialog import EndgameLabDialog
from .glide_views import ScrollPane, WORKSPACE_MARGIN
from .opening_dialog import OpeningLabDialog
from .theme import StyledButton


class OpeningWorkspace(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="Glide.TFrame")
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.title = ttk.Label(self, text=app.t("opening.title"), style="Glide.TLabel")
        self.title.grid(row=0, column=0, sticky="w", padx=WORKSPACE_MARGIN, pady=(8, 0))
        route = app.navigation.current
        self.repertoire_id = route.entity_id if route.entity_kind == "repertoire" else None
        self._mount()

    def _mount(self) -> None:
        old_host = getattr(self, "host", None)
        if old_host is not None and old_host.winfo_exists():
            old_host.destroy()
        self.host = ScrollPane(self, self.app.theme.window)
        self.host.canvas.configure(width=1, height=1)
        self.host.content.columnconfigure(0, weight=1)
        self.host.grid(row=1, column=0, sticky="nsew")
        self.lab = OpeningLabDialog(
            self.app,
            parent=self.host.content,
            embedded=True,
            focus_repertoire=self.repertoire_id is not None,
            repertoire_id=self.repertoire_id,
        )
        self.host.track_actions(self.lab.frame)

    def set_theme(self, roles) -> None:
        self.host.configure(bg=roles["bg"])
        self.host.canvas.configure(bg=roles["bg"])
        self.host.content.configure(bg=roles["bg"])
        if self.lab.board.winfo_exists():
            self.lab.board.set_theme(self.app.theme)
            self.lab._size_columns()

    def relabel(self) -> None:
        self.title.configure(text=self.app.t("opening.title"))
        if self.lab.frame.winfo_exists():
            self.lab.relabel()

    def refresh(self) -> None:
        if not self.lab.frame.winfo_exists():
            route = self.app.navigation.current
            self.repertoire_id = (
                route.entity_id
                if route.area is WorkspaceArea.OPENING and route.entity_kind == "repertoire"
                else None
            )
            self._mount()
            return
        route = self.app.navigation.current
        repertoire_id = (
            route.entity_id
            if route.area is WorkspaceArea.OPENING and route.entity_kind == "repertoire"
            else None
        )
        refreshed = False
        if repertoire_id is not None and repertoire_id != self.repertoire_id:
            self.repertoire_id = repertoire_id
            self.lab.repertoire = None
            self.lab._load_repertoires(repertoire_id=repertoire_id)
            repertoire_ids = [item.repertoire_id for item in self.lab._repertoires]
            if repertoire_id in repertoire_ids:
                self.lab.rep_picker.current(repertoire_ids.index(repertoire_id))
                self.lab._select_repertoire()
                refreshed = True
        if not refreshed:
            self.lab._refresh()


class EndgameWorkspace(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="Glide.TFrame")
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.title = ttk.Label(self, text=app.t("endgame.title"), style="Glide.TLabel")
        self.title.grid(row=0, column=0, sticky="w", padx=WORKSPACE_MARGIN, pady=(8, 0))
        self.initial_fen = None
        self._mount()

    def _mount(self) -> None:
        old_host = getattr(self, "host", None)
        if old_host is not None and old_host.winfo_exists():
            old_host.destroy()
        self.host = ScrollPane(self, self.app.theme.window)
        self.host.canvas.configure(width=1, height=1)
        self.host.content.columnconfigure(0, weight=1)
        self.host.grid(row=1, column=0, sticky="nsew")
        self.lab = EndgameLabDialog(self.app, parent=self.host.content, embedded=True)
        self.host.track_actions(self.lab.frame)
        if self.initial_fen is not None:
            self.lab.inspect_position(self.initial_fen)

    def set_theme(self, roles) -> None:
        self.host.configure(bg=roles["bg"])
        self.host.canvas.configure(bg=roles["bg"])
        self.host.content.configure(bg=roles["bg"])
        if self.lab.board.winfo_exists():
            self.lab.board.set_theme(self.app.theme)
            self.lab.fit_columns()

    def relabel(self) -> None:
        self.title.configure(text=self.app.t("endgame.title"))
        if self.lab.frame.winfo_exists():
            self.lab.relabel()

    def refresh(self) -> None:
        if not self.lab.frame.winfo_exists():
            self._mount()

    def inspect_position(self, fen: str) -> None:
        self.initial_fen = fen
        self.lab.inspect_position(fen)


class PositionWorkspace(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=WORKSPACE_MARGIN, style="Glide.TFrame")
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.title = ttk.Label(self, text=app.t("editor.title"), style="Glide.TLabel")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.subtitle = ttk.Label(self, text=app.t("editor.empty_positions"), style="Glide.TLabel")
        self.subtitle.grid(row=1, column=0, sticky="w", pady=(0, 12))
        self.positions = {}
        self.tree = ttk.Treeview(self, columns=("note",), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text=app.t("editor.name"))
        self.tree.heading("note", text=app.t("editor.note"))
        self.tree.column("note", width=280, anchor="w")
        self.tree.grid(row=2, column=0, sticky="nsew")
        self.tree_scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree_scroll.grid(row=2, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda _event: self.open_selected())
        self.tree.bind("<Return>", lambda _event: self.open_selected())
        self.tree.bind("<KP_Enter>", lambda _event: self.open_selected())
        actions = ttk.Frame(self, style="Glide.TFrame")
        actions.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.open_button = StyledButton(actions, text=app.t("editor.open"), command=self.open_selected)
        self.new_button = StyledButton(actions, text=app.t("editor.new_position"), command=self.new_position)
        self.new_button.pack(side="left", padx=(0, WORKSPACE_MARGIN))
        self.open_button.pack(side="left")
        self.status = ttk.Label(self, style="Glide.TLabel")
        self.status.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self._status_key = None
        self.refresh()

    def relabel(self) -> None:
        t = self.app.t
        self.title.configure(text=t("editor.title"))
        self.subtitle.configure(text=t("editor.empty_positions"))
        self.tree.heading("#0", text=t("editor.name"))
        self.tree.heading("note", text=t("editor.note"))
        self.open_button.configure(text=t("editor.open"))
        self.new_button.configure(text=t("editor.new_position"))
        if self._status_key is not None:
            self.status.configure(text=t(self._status_key))

    def _show_status(self, key: str | None = None, *, detail: str = "") -> None:
        self._status_key = key
        self.status.configure(text=self.app.t(key) if key else detail)

    def refresh(self) -> None:
        self.positions.clear()
        self.tree.grid_remove()
        self.tree_scroll.grid_remove()
        self.rowconfigure(2, weight=0)
        self.subtitle.grid()
        self.open_button.state(("disabled",))
        self.tree.delete(*self.tree.get_children())
        if self.app.db is None:
            self._show_status("editor.profile")
            self.open_button.state(("disabled",))
            return
        try:
            entries = self.app.db.saved_positions(include_archived=False)
        except (StorageError, sqlite3.Error) as error:
            self._show_status(detail=str(error))
            return
        for entry in entries:
            self.positions[entry.position_id] = entry
            self.tree.insert(
                "", "end", iid=entry.position_id,
                text=entry.title, values=(entry.note,),
            )
        if entries:
            self.subtitle.grid_remove()
            self.tree.grid()
            self.tree_scroll.grid()
            self.rowconfigure(2, weight=1)
            self.open_button.state(("!disabled",))
        self._show_status()

    def open_selected(self) -> None:
        selection = self.tree.selection()
        if not selection:
            self._show_status("editor.select_position")
            return
        position = self.positions.get(selection[0])
        if position is None:
            self.refresh()
            return
        self.app._open_position_editor(saved_position=position)
        self.refresh()

    def new_position(self) -> None:
        self.app._open_position_editor(ChessGame())
        self.refresh()
