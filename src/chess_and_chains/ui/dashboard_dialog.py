"""Native dashboard over the read-only Application projections.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from tkinter import ttk

from glide_bento.charts import ProgressBar

from glide_shell import modal_session

from ..application.commands import CommandContext, CommandId, CommandStatus
from ..application.library import LibraryKind
from ..application.viewmodels import StatusNotice, ViewStatus, build_dashboard_view
from ..engines.bot import EngineConfigError
from ..puzzles.catalog import IndexedPuzzlePack
from .glide_views import bento_context, get_statistics, update_training_progress


class DashboardDialog:
    def __init__(self, app):
        self.app = app
        self.t = app.t
        self.window = modal_session.create_dialog(app.root, self.t("dashboard.title"), background=app.theme.acetate,
                                                   transient=bool(app.root.winfo_viewable()))
        body = ttk.Frame(self.window, padding=12, style="Glide.TFrame")
        body.pack(fill="both", expand=True)
        self.status = ttk.Label(body, justify="left", wraplength=550, style="Glide.TLabel")
        self.status.pack(anchor="w", pady=(0, 6))
        self.training_progress = ProgressBar(body, value=None, context=bento_context(app, self.window))
        self.training_progress.pack(fill="x", pady=(0, 6))
        self.items = ttk.Treeview(body, columns=("kind", "title", "detail"), show="headings",
                                  height=10, selectmode="browse")
        for column, key, width in (
            ("kind", "library.type_heading", 100), ("title", "library.title_heading", 200),
            ("detail", "library.details_heading", 210),
        ):
            self.items.heading(column, text=self.t(key))
            self.items.column(column, width=width, anchor="w")
        self.items.pack(fill="both", expand=True)
        self.items.bind("<Return>", lambda _event: self._open_selected())
        self.items.bind("<Double-1>", lambda _event: self._open_selected())
        actions = ttk.Frame(body, style="Glide.TFrame")
        actions.pack(fill="x", pady=(6, 0))
        ttk.Button(actions, text=self.t("dashboard.reopen"), command=self._open_selected).pack(side="left")
        ttk.Button(actions, text=self.t("dashboard.refresh"), command=self.refresh).pack(side="left", padx=6)
        ttk.Button(actions, text=self.t("button.close"), command=self.window.destroy).pack(side="right")
        self._entries = {}
        self.refresh()
        self.items.focus_set()

    def refresh(self) -> None:
        try:
            config = self.app._configured_engine(self.app.settings)
            engine_ready = not config.is_mock
        except (EngineConfigError, KeyError, OSError, ValueError):
            engine_ready = False
        pack_ready = isinstance(self.app.pack, IndexedPuzzlePack) and self.app.pack.manifest.count > 0
        resources = (
            StatusNotice(ViewStatus.READY if engine_ready else ViewStatus.UNAVAILABLE, "engine",
                         "dashboard.engine_ready" if engine_ready else "dashboard.engine_unavailable"),
            StatusNotice(
                ViewStatus.LOADING if self.app._pack_loading else ViewStatus.READY if pack_ready else ViewStatus.UNAVAILABLE,
                "pack",
                "puzzle.pack_loading" if self.app._pack_loading else
                "dashboard.pack_ready" if pack_ready else "dashboard.pack_unavailable",
            ),
        )
        active = self.t("dashboard.active_game") if self.app.game.can_undo or self.app.game.can_redo else None
        self.view = build_dashboard_view(self.app.db, active_game_label=active, resource_notices=resources)
        selection = self.items.selection()
        self.items.delete(*self.items.get_children())
        self._entries.clear()
        for section in (self.view.recent_games, self.view.recent_studies, self.view.recent_positions,
                        self.view.recent_repertoires):
            for item in section.items:
                iid = f"{item.kind}:{item.item_id}"
                self._entries[iid] = item
                self.items.insert("", "end", iid=iid, values=(self.t(section.title_key), item.title, item.subtitle))
        if selection and selection[0] in self._entries:
            self.items.selection_set(selection[0])
        messages = [self.t(notice.message_key) for notice in self.view.notices]
        if self.view.active_game_label:
            messages.append(self.view.active_game_label)
        if self.view.due_review_count:
            messages.append(self.t("dashboard.review_due", count=self.view.due_review_count))
        self.status.configure(text="\n".join(messages))
        update_training_progress(self.training_progress, get_statistics(self.app.db), self.t)

    def _open_selected(self) -> None:
        selection = self.items.selection()
        item = self._entries.get(selection[0]) if selection else None
        if item is None:
            return
        result = self.app.command_bus.dispatch(
            CommandId.LIBRARY_OPEN, CommandContext(entity_id=item.item_id, expected_revision=item.revision),
            {"kind": LibraryKind(item.kind)},
        )
        if result.status is not CommandStatus.OK and result.error is not None:
            self.status.configure(text=self.t("library.error", error=result.error.detail))
        elif self.window.winfo_exists():
            self.refresh()
