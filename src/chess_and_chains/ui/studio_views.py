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
from .glide_views import BoardPreview, ScrollPane, WORKSPACE_MARGIN, bento_context, workspace_card
from .opening_dialog import OpeningLabDialog
from .theme import StyledButton


class OpeningWorkspace(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="Glide.TFrame")
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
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
        self.host.grid(row=0, column=0, sticky="nsew")
        self.lab = OpeningLabDialog(
            self.app,
            parent=self.host.content,
            embedded=True,
            focus_repertoire=self.repertoire_id is not None,
            repertoire_id=self.repertoire_id,
        )
        self.title = self.lab.title
        self.host.track_actions(self.lab.frame)

    def set_theme(self, roles) -> None:
        for card in self.lab.surfaces:
            card.set_theme(bento_context(self.app, card))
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
        self.rowconfigure(0, weight=1)
        self.initial_fen = None
        self._mount()

    def _mount(self) -> None:
        old_host = getattr(self, "host", None)
        if old_host is not None and old_host.winfo_exists():
            old_host.destroy()
        self.host = ScrollPane(self, self.app.theme.window)
        self.host.canvas.configure(width=1, height=1)
        self.host.content.columnconfigure(0, weight=1)
        self.host.grid(row=0, column=0, sticky="nsew")
        self.lab = EndgameLabDialog(self.app, parent=self.host.content, embedded=True)
        self.title = self.lab.title
        self.host.track_actions(self.lab.frame)
        if self.initial_fen is not None:
            self.lab.inspect_position(self.initial_fen)

    def set_theme(self, roles) -> None:
        for card in self.lab.surfaces:
            card.set_theme(bento_context(self.app, card))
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


class PositionWorkspace(ScrollPane):
    def __init__(self, parent, app):
        super().__init__(parent, app.theme.window)
        self.app = app
        self.library = workspace_card(self.content, app, "positions")
        self.library.pack(fill="x", padx=WORKSPACE_MARGIN)
        panel = self.library.body
        panel.columnconfigure(0, weight=1)
        self.title = ttk.Label(panel, text=app.t("editor.title"), style="Workspace.Title.TLabel")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.subtitle = ttk.Label(panel, text=app.t("editor.empty_positions"), style="Glide.Paper.TLabel")
        self.subtitle.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        panel.bind("<Configure>", lambda event: self.subtitle.configure(wraplength=max(1, event.width)), add="+")
        self.preview = BoardPreview(panel, app, size=252)
        self.preview.grid(row=2, column=0, columnspan=2, pady=(0, WORKSPACE_MARGIN))
        self.preview.configure(bg=app.theme.paper)
        self.preview.set_position(ChessGame().state, app.t("editor.new_position"))
        self.positions = {}
        self.tree = ttk.Treeview(panel, height=8, columns=("note",), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text=app.t("editor.name"))
        self.tree.heading("note", text=app.t("editor.note"))
        self.tree.column("note", width=280, anchor="w")
        self.tree.grid(row=2, column=0, sticky="nsew")
        self.tree_scroll = ttk.Scrollbar(panel, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree_scroll.grid(row=2, column=1, sticky="ns")
        self.tree.bind("<Double-1>", lambda _event: self.open_selected())
        self.tree.bind("<Return>", lambda _event: self.open_selected())
        self.tree.bind("<KP_Enter>", lambda _event: self.open_selected())
        actions = ttk.Frame(panel, style="Glide.Paper.TFrame")
        actions.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.open_button = StyledButton(actions, text=app.t("editor.open"), command=self.open_selected)
        self.new_button = StyledButton(actions, text=app.t("editor.new_position"), command=self.new_position)
        self.new_button.pack(side="left", padx=(0, WORKSPACE_MARGIN))
        self.open_button.pack(side="left")
        self.status = ttk.Label(panel, style="Glide.Paper.TLabel")
        self.status.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self._status_key = None
        self.track_actions(panel)
        self.refresh()

    def set_theme(self, roles):
        self.preview.configure(bg=self.app.theme.paper)
        self.preview.set_position(ChessGame().state, self.app.t("editor.new_position"))
        self.library.set_theme(bento_context(self.app, self))
        for widget in (self, self.canvas, self.content):
            widget.configure(bg=roles["bg"])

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
        if key or detail:
            self.status.grid()
        else:
            self.status.grid_remove()

    def refresh(self) -> None:
        self.positions.clear()
        self.tree.grid_remove()
        self.tree_scroll.grid_remove()
        self.library.body.rowconfigure(2, weight=0)
        self.subtitle.grid()
        self.preview.grid()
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
            self.preview.grid_remove()
            self.tree.grid()
            self.tree_scroll.grid()
            self.library.body.rowconfigure(2, weight=1)
            self.tree.selection_set(self.tree.get_children()[0])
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
