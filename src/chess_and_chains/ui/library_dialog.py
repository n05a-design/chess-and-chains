"""Unified Library dialog over games, studies, positions, and repertoires (F25.5).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from glide_shell import modal_session, window_lifetime

from ..application.library import LibraryEntry, LibraryKind, LibraryQuery, query_unified_library


class UnifiedLibraryDialog:
    def __init__(self, app):
        self.app = app
        self.t = app.t
        self.db = app.db
        self._entries: dict[str, LibraryEntry] = {}

        w = self.window = modal_session.create_dialog(
            app.root, self.t("library.unified_title"),
            background=app.theme.acetate, transient=bool(app.root.winfo_viewable()),
        )
        self.scope = window_lifetime.scope_for(w)
        w.columnconfigure(0, weight=1)
        w.rowconfigure(1, weight=1)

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

        body = ttk.Frame(w, padding=(10, 4), style="Glide.TFrame")
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            body, columns=("kind", "title", "subtitle", "date"),
            show="headings", selectmode="browse", height=12,
        )
        for col, title, width in (
            ("kind", "Type", 90),
            ("title", "Title", 220),
            ("subtitle", "Details", 220),
            ("date", "Timestamp", 160),
        ):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda _: self._open_selected())

        bottom = ttk.Frame(w, padding=10, style="Glide.TFrame")
        bottom.grid(row=2, column=0, sticky="ew")
        ttk.Button(bottom, text=self.t("library.open_selected"), command=self._open_selected).pack(side="left")
        self.status = ttk.Label(bottom, style="Glide.TLabel")
        self.status.pack(side="left", padx=12)

        self._refresh()
        modal_session.remember_focus(w, app.root)

    def _refresh(self) -> None:
        kind_raw = self.kind_var.get()
        kinds = tuple(LibraryKind) if kind_raw == "all" else (LibraryKind(kind_raw),)
        page = query_unified_library(
            self.db,
            LibraryQuery(kinds=kinds, text=self.query_var.get().strip(), limit=100),
        )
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
        self.status.configure(text=f"{page.total_count} entries")

    def _open_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        entry = self._entries.get(sel[0])
        if entry is None:
            return
        kind = entry.ref.kind
        eid = entry.ref.entity_id
        self.window.destroy()
        if kind is LibraryKind.GAME:
            saved = self.db.load_game(int(eid))
            self.app._open_saved_replay(saved)
        elif kind is LibraryKind.STUDY:
            self.app._open_studies(study_id=eid, origin="library")
        elif kind is LibraryKind.POSITION:
            pos = self.db.load_position(eid)
            self.app._open_position_editor(saved_position=pos, source=pos.source)
        elif kind is LibraryKind.REPERTOIRE:
            self.app._open_opening_lab(focus_repertoire=True, repertoire_id=eid)
