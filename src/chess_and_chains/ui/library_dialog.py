"""Unified Library dialog over games, studies, positions, and repertoires (F25.5).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from glide_shell import modal_session, window_lifetime

from ..application.commands import CommandContext, CommandId, CommandStatus
from ..application.library import (
    LibraryAction,
    LibraryEntry,
    LibraryKind,
    LibraryPage,
    LibraryQuery,
    apply_library_action,
    library_metadata,
)
from ..storage import StorageError
from .dialogs import place_dialog
from .tk_compat import combobox_selection

# Order matches the labels of the sort combobox; index 0 is the default.
SORT_KEYS = ("date_desc", "title_asc")


class UnifiedLibraryDialog:
    def __init__(self, app):
        self.app = app
        self.t = app.t
        self.page: LibraryPage | None = None
        self._entries: dict[str, LibraryEntry] = {}

        w = self.window = modal_session.create_dialog(
            app.root, self.t("library.unified_title"),
            background=app.theme.acetate, transient=bool(app.root.winfo_viewable()), withdrawn=True,
        )
        self.scope = window_lifetime.scope_for(w)
        w.columnconfigure(0, weight=1)

        top = ttk.Frame(w, padding=(10, 10, 10, 4), style="Glide.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        self.kind_var = tk.StringVar(w, value="all")
        self.kind_box = ttk.Combobox(
            top, state="readonly", width=16, textvariable=self.kind_var,
            values=("all", *(k.value for k in LibraryKind)), style="Glide.TCombobox",
        )
        self.kind_box.pack(side="left", padx=(0, 6))
        self.kind_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())

        self.query_var = tk.StringVar(w)
        entry = ttk.Entry(top, textvariable=self.query_var, width=28, style="Glide.TEntry")
        entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        entry.bind("<Return>", lambda _: self._refresh())
        ttk.Button(top, text=self.t("study.search"), command=self._refresh).pack(side="left")
        ttk.Button(top, text=self.t("study.search_games"), command=self._search_study_games).pack(side="left", padx=4)

        controls = ttk.Frame(w, padding=(10, 0), style="Glide.TFrame")
        controls.grid(row=1, column=0, sticky="ew")
        w.rowconfigure(2, weight=1)
        self.sort_labels = (self.t("library.sort_recent"), self.t("library.sort_title"))
        self.sort_box = ttk.Combobox(controls, state="readonly", values=self.sort_labels, width=22,
                                     style="Glide.TCombobox")
        self.sort_box.current(0)
        self.sort_box.pack(side="left")
        self.sort_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        self.favorites = tk.BooleanVar(w)
        self.archived = tk.BooleanVar(w)
        ttk.Checkbutton(controls, text=self.t("library.favorites"), variable=self.favorites,
                        command=self._refresh).pack(side="left", padx=6)
        ttk.Checkbutton(controls, text=self.t("library.include_archived"), variable=self.archived,
                        command=self._refresh).pack(side="left")

        body = ttk.Frame(w, padding=(10, 4), style="Glide.TFrame")
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            body, columns=("kind", "title", "subtitle", "date"),
            show="headings", selectmode="browse", height=12,
        )
        for col, title, width in (
            ("kind", "library.type_heading", 90),
            ("title", "library.title_heading", 220),
            ("subtitle", "library.details_heading", 220),
            ("date", "library.date_heading", 160),
        ):
            self.tree.heading(col, text=self.t(title))
            self.tree.column(col, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda _: self._open_selected())
        self.tree.bind("<Return>", lambda _: self._open_selected())

        bottom = ttk.Frame(w, padding=10, style="Glide.TFrame")
        bottom.grid(row=3, column=0, sticky="ew")
        ttk.Button(bottom, text=self.t("library.open_selected"), command=self._open_selected).pack(side="left")
        self.actions = ttk.Menubutton(bottom, text=self.t("library.actions"))
        self.actions_menu = tk.Menu(self.actions, tearoff=False, postcommand=self._update_actions)
        self.actions.configure(menu=self.actions_menu)
        self.actions.pack(side="left", padx=(4, 0))
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._update_actions())
        self.previous = ttk.Button(bottom, text=self.t("library.previous_page"), command=lambda: self._turn_page(-1))
        self.previous.pack(side="left", padx=(12, 4))
        self.next = ttk.Button(bottom, text=self.t("library.next_page"), command=lambda: self._turn_page(1))
        self.next.pack(side="left")
        self.status = ttk.Label(w, style="Glide.TLabel", wraplength=640)
        self.status.grid(row=4, column=0, sticky="w", padx=10, pady=(0, 8))

        self._refresh()
        self._update_actions()
        modal_session.remember_focus(w, app.root)
        place_dialog(w, app.root)
        w.deiconify()

    def _search_study_games(self) -> None:
        from .study_game_search import open_study_game_search

        open_study_game_search(self.app, self.window)

    def _refresh(self) -> None:
        kind_raw = self.kind_var.get()
        kinds = tuple(LibraryKind) if kind_raw == "all" else (LibraryKind(kind_raw),)
        try:
            query = LibraryQuery(
                kinds=kinds, text=self.query_var.get().strip(), limit=100,
                sort_by=SORT_KEYS[combobox_selection(self.sort_box, len(SORT_KEYS)) or 0],
                favorites_only=self.favorites.get(), include_archived=self.archived.get(),
            )
        except ValueError as error:
            self._clear_results()
            self.status.configure(text=self.t("library.error", error=str(error)))
            return
        self._show_page(query)

    def _turn_page(self, direction: int) -> None:
        page = self.page
        if page is not None and ((direction < 0 and page.offset) or (direction > 0 and page.has_more)):
            self._show_page(replace(page.query, offset=page.offset + direction * page.limit, snapshot=page.snapshot))

    def _show_page(self, query: LibraryQuery) -> None:
        result = self.app.command_bus.dispatch(CommandId.LIBRARY_SEARCH, CommandContext(), {"query": query})
        if result.status is not CommandStatus.OK:
            self._clear_results()
            self.status.configure(text=self.t("library.error", error=result.error.detail))
            return
        page = self.page = result.data
        selected = self.tree.selection()
        focus = self.tree.focus()
        self._entries.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for entry in page.entries:
            iid = f"{entry.ref.kind.value}:{entry.ref.entity_id}"
            self._entries[iid] = entry
            self.tree.insert(
                "", "end", iid=iid,
                values=(entry.ref.kind.value, entry.title, entry.subtitle, entry.sort_timestamp[:19]),
            )
        if selected and selected[0] in self._entries:
            self.tree.selection_set(selected[0])
        if focus in self._entries:
            self.tree.focus(focus)
        self.previous.state(("!disabled",) if page.offset else ("disabled",))
        self.next.state(("!disabled",) if page.has_more else ("disabled",))
        self._update_actions()
        self.status.configure(text=self.t("library.page_status", start=page.offset + bool(page.entries),
                                          end=page.offset + len(page.entries), total=page.total_count))

    def _clear_results(self) -> None:
        self.page = None
        self._entries.clear()
        self.tree.delete(*self.tree.get_children())
        self.previous.state(("disabled",))
        self.next.state(("disabled",))
        self._update_actions()

    def _selection(self) -> LibraryEntry | None:
        selected = self.tree.selection()
        return self._entries.get(selected[0]) if selected else None

    def _update_actions(self) -> None:
        self.actions_menu.delete(0, "end")
        entry = self._selection()
        self.actions.state(("!disabled",) if entry is not None else ("disabled",))
        if entry is None:
            return
        labels = {
            LibraryAction.EDIT_METADATA: "library.labels" if entry.ref.kind is LibraryKind.GAME else "library.edit_metadata",
            LibraryAction.DUPLICATE: "library.duplicate",
            LibraryAction.FAVORITE: "library.unfavorite" if entry.favorite else "library.favorite",
            LibraryAction.ARCHIVE: "library.unarchive" if entry.archived else "library.archive",
            LibraryAction.DELETE: "editor.delete",
            LibraryAction.EXPORT: "library.export_entry",
        }
        for action, label in labels.items():
            if entry.capabilities.allows(action):
                self.actions_menu.add_command(label=self.t(label), command=lambda current=action: self._act(current))

    def _act(self, action: LibraryAction) -> None:
        entry = self._selection()
        if entry is None or not entry.capabilities.allows(action):
            return
        db = self.app.db
        try:
            if entry.ref.kind is LibraryKind.GAME and action is LibraryAction.EDIT_METADATA:
                self.app._edit_archive_labels(int(entry.ref.entity_id))
            else:
                options = {}
                if action in (LibraryAction.EDIT_METADATA, LibraryAction.DUPLICATE):
                    title, note = library_metadata(db, entry)
                    title = simpledialog.askstring(self.t("library.actions"), self.t("editor.name"),
                                                   initialvalue=title, parent=self.window)
                    if title is None:
                        return
                    options["title"] = title
                    if action is LibraryAction.EDIT_METADATA:
                        note = simpledialog.askstring(self.t("library.edit_metadata"), self.t("editor.note"),
                                                      initialvalue=note, parent=self.window)
                        if note is None:
                            return
                        options["note"] = note
                elif action is LibraryAction.DELETE:
                    if not messagebox.askyesno(
                        self.t("editor.delete"), self.t("library.confirm_delete_entry", title=entry.title),
                        parent=self.window, default=messagebox.NO,
                    ):
                        return
                elif action is LibraryAction.EXPORT:
                    suffix = "fen" if entry.ref.kind is LibraryKind.POSITION else "pgn"
                    path = filedialog.asksaveasfilename(parent=self.window, defaultextension=f".{suffix}",
                                                      filetypes=[(suffix.upper(), f"*.{suffix}")])
                    if not path:
                        return
                    options["destination"] = Path(path)
                apply_library_action(db, entry, action, **options)
                if action is LibraryAction.DELETE:
                    self.app.navigation.invalidate_entity(entry.ref.kind.value, entry.ref.entity_id)
            if action is LibraryAction.EXPORT:
                self.status.configure(text=self.t("library.export_done"))
            else:
                page = self.page
                if page is not None:
                    self._show_page(replace(page.query, snapshot=None, offset=0))
        except (StorageError, sqlite3.Error, ValueError, OSError, KeyError) as error:
            self.status.configure(text=self.t("library.error", error=error))

    def _open_selected(self) -> None:
        entry = self._selection()
        if entry is None or not entry.capabilities.can_open:
            return
        result = self.app.command_bus.dispatch(
            CommandId.LIBRARY_OPEN,
            CommandContext(entity_id=entry.ref.entity_id, expected_revision=entry.revision),
            {"kind": entry.ref.kind},
        )
        if not self.window.winfo_exists():
            return
        if result.status is CommandStatus.OK:
            self.window.destroy()
        elif result.error is not None:
            self.status.configure(text=self.t("library.error", error=result.error.detail))
