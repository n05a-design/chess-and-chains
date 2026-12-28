"""Study library and board in the existing native desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from concurrent.futures import CancelledError
from dataclasses import replace
from pathlib import Path
from queue import Empty, SimpleQueue
import sqlite3
from threading import Event, Thread
from time import perf_counter
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from uuid import uuid4

from glide_shell import modal_session, window_lifetime

from .dialogs import place_dialog
from ..application.navigation import AppRoute, OpenIntent, WorkspaceArea
from ..application.study_tools import OpenedStudy, StudyOpenRequest, load_study
from ..chess import ChessRules, Color, GameStatus, square_name, to_san
from ..chess.annotations import ArrowMark, MarkColor, SquareMark, parse_board_marks, update_board_marks
from ..chess.game import ChessGame
from ..chess.studies import AnnotationAnchor, StudyAnnotation, StudyGame
from ..chess.study_pgn import export_study_pgn, parse_study_pgn, read_study_pgn
from ..engines.analysis import AnalysisProgress, AnalysisRequest, JobStatus
from ..puzzles.personal import ExerciseSource
from ..storage import StorageError
from ..storage.exchange import write_atomic_export
from ..storage.studies import StudyConflict
from .analysis_dialog import AnalysisDialog
from .board import BoardCanvas
from .pieces import OwnerSvgPieces
from .tk_compat import combobox_selection
from .theme import clip_button_text


_LOCAL_ERRORS = (ValueError, StorageError, sqlite3.Error, RuntimeError, OSError, KeyError)


class StudyDialog:
    def __init__(
        self,
        app,
        incoming: StudyGame | None = None,
        origin: str = "position",
        *,
        study_id: str | None = None,
        game_id: str | None = None,
        parent: tk.Misc | None = None,
        embedded: bool = False,
        show_catalog: bool = True,
        on_library_change=None,
    ):
        self.app = app
        self.t = app.t
        self.store = app.db.studies
        self.origin = origin
        self.incoming = incoming
        self.embedded = embedded
        self.show_catalog = show_catalog
        self.on_library_change = on_library_change
        self._initial_study_id = study_id
        self._initial_game_id = game_id
        self._initial_node_id = None
        self.study = None
        self.game = None
        self.node_id = None
        self._undo = None
        self._job = None
        self._import_stop = None
        self._rendered_game = None
        self._tree_structure = None
        self._tree_state_cache = {}
        self._tree_rules = None
        self._notation = {}
        self._load_stop = None
        self._load_job = None
        self._load_callback = None
        self._load_feedback = None
        self._load_request = None
        self._resume_request = None
        self._game_controls = []
        self._localized_controls = []
        place_over_owner = not embedded and bool(app.root.winfo_viewable())
        if embedded:
            if parent is None:
                raise ValueError("An embedded study editor requires a parent widget.")
            self.window = app.root
            self._lifecycle_widget = parent
            self.scope = window_lifetime.scope_for(parent)
            frame = ttk.Frame(parent, style="Glide.Paper.TFrame")
            frame.pack(fill="both", expand=True)
        else:
            w = self.window = modal_session.create_dialog(
                app.root, self.t("study.title"), background=app.theme.acetate,
                transient=place_over_owner, withdrawn=place_over_owner,
            )
            self._lifecycle_widget = w
            self.scope = window_lifetime.scope_for(w)
            w.columnconfigure(0, weight=1)
            w.rowconfigure(0, weight=1)
            frame = ttk.Frame(w, padding=10, style="Glide.Paper.TFrame")
            frame.grid(sticky="nsew")
        self.frame = frame
        editor_row = 2 if show_catalog else 0
        frame.rowconfigure(editor_row, weight=1)
        if embedded:
            frame.columnconfigure(0, weight=4, uniform="study-editor")
            frame.columnconfigure(1, weight=5, uniform="study-editor")
        else:
            frame.columnconfigure(0, weight=2)
            frame.columnconfigure(1, weight=1)
        self.query = tk.StringVar(frame)
        self.archived = tk.BooleanVar(
            frame, value=self.store.get(study_id).archived if study_id else False,
        )
        self.favorites = tk.BooleanVar(frame)
        catalog = ttk.Frame(frame, style="Glide.Paper.TFrame")
        if show_catalog:
            catalog.grid(row=0, column=0, columnspan=2, sticky="ew")
        entry = ttk.Entry(catalog, textvariable=self.query, width=24, style="Glide.TEntry")
        entry.pack(side="left")
        entry.bind("<Return>", lambda _: self._library())
        ttk.Button(catalog, text=self.t("study.search"), command=self._library).pack(side="left")
        ttk.Button(catalog, text=self.t("study.search_games"), command=self._search_games).pack(side="left")
        ttk.Checkbutton(catalog, text=self.t("study.archived"), variable=self.archived,
                        command=self._library).pack(side="left")
        ttk.Checkbutton(catalog, text=self.t("study.favorites"), variable=self.favorites,
                        command=self._library).pack(side="left")
        self.study_picker = ttk.Combobox(catalog, state="readonly", width=32, style="Glide.TCombobox")
        self.study_picker.pack(side="left", fill="x", expand=True, padx=4)
        self.study_picker.bind("<<ComboboxSelected>>", lambda _: self._open_study())

        library_actions = ttk.Frame(frame, style="Glide.Paper.TFrame")
        if show_catalog:
            library_actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        self._buttons(library_actions, (
            ("new", self._new), ("details", self._details), ("favorite", self._favorite),
            ("archive", self._archive), ("duplicate", self._duplicate), ("delete", self._delete),
            ("import_file", lambda: self._import(False)), ("paste_pgn", lambda: self._import(True)),
            ("cancel", self._cancel_import), ("copy_here", self._accept_incoming),
        ), columns=5)
        self.board = BoardCanvas(frame, self._play, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
                                 artwork=app.board._artwork, translator=self.t, theme=app.theme)
        self.board.configure(width=440, height=336 if embedded else 440)
        self.board.set_orientation(app.orientation)
        self.board.set_mark_handler(self._on_board_mark)
        self.board.grid(row=editor_row, column=0, sticky="new" if embedded else "nsew", padx=(0, 8))
        sidebar = ttk.Frame(frame, style="Glide.Paper.TFrame")
        sidebar.grid(row=editor_row, column=1, sticky="nsew")
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(3, weight=1)
        self.game_picker = ttk.Combobox(sidebar, state="readonly", width=38, style="Glide.TCombobox")
        self.game_picker.grid(row=0, column=0, sticky="ew")
        self.game_picker.bind("<<ComboboxSelected>>", lambda _: self._open_game())
        feedback = ttk.Frame(sidebar, style="Glide.Paper.TFrame")
        feedback.grid(row=1, column=0, sticky="ew")
        self.status = ttk.Label(feedback, style="Glide.Paper.TLabel", wraplength=340)
        self.status.grid(row=0, column=0, sticky="w")
        self.cancel_load_button = app._button(feedback, self.t("study.load_cancel"), self._cancel_load_action, stretch=False)
        self.cancel_load_button.grid(row=1, column=0, sticky="w", pady=(2, 4))
        self.cancel_load_button.grid_remove()
        navigation = ttk.Frame(sidebar, style="Glide.Paper.TFrame")
        navigation.grid(row=2, column=0, sticky="ew")
        self._buttons(navigation, (
            ("root", lambda: self._go("root")), ("back", lambda: self._go("back")),
            ("next", lambda: self._go("next")), ("end", lambda: self._go("end")),
            ("game_up", lambda: self._order_game(-1)), ("game_down", lambda: self._order_game(1)),
            ("game_delete", self._delete_game), ("export", lambda: self._export(False)),
            ("export_all", lambda: self._export(True)),
        ), columns=3, game_controls=True)
        self.tree = ttk.Treeview(sidebar, show="tree", selectmode="browse", height=8)
        self.tree.grid(row=3, column=0, sticky="nsew", pady=5)
        self.tree.bind("<<TreeviewSelect>>", self._tree_selected)
        self.notes = ttk.Label(sidebar, style="Glide.Paper.TLabel", wraplength=340)
        self.notes.grid(row=4, column=0, sticky="ew")

        def wrap_sidebar(event):
            for label in (self.notes, self.status):
                if int(label.cget("wraplength")) != event.width:
                    label.configure(wraplength=event.width)

        if embedded:
            sidebar.bind("<Configure>", wrap_sidebar, add="+")
        tools = ttk.Frame(frame, style="Glide.Paper.TFrame")
        tools.grid(row=editor_row + 1, column=0, columnspan=2, sticky="ew")
        self._buttons(tools, (
            ("main", self._promote), ("branch_delete", self._delete_branch), ("undo", self._recover_edit),
            ("comment", self._comment), ("nag", self._nag), ("marks", self._edit_marks), ("editor", self._position_editor),
            ("analyze", self._analyze), ("analysis_workspace", self._analysis_workspace),
            ("analysis_open", self._saved_analysis), ("analysis_cancel", self._cancel_analysis),
            ("use_pv", self._use_pv), ("learn", self._learn),
        ), columns=4, game_controls=True)
        marks_bar = ttk.Frame(frame, style="Glide.Paper.TFrame")
        marks_bar.grid(row=editor_row + 2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.mark_color_var = tk.StringVar(frame, value=MarkColor.GREEN.value)
        self.mark_color_picker = ttk.Combobox(
            marks_bar, state="readonly", width=6, textvariable=self.mark_color_var,
            values=tuple(c.value for c in MarkColor), style="Glide.TCombobox",
        )
        self.mark_color_picker.pack(side="left", padx=(0, 4))
        self.mark_mode_var = tk.BooleanVar(frame, value=False)
        marks_toggle = ttk.Checkbutton(
            marks_bar, text=self.t("study.marks"), variable=self.mark_mode_var,
            command=self._toggle_mark_mode,
        )
        marks_toggle.pack(side="left", padx=(0, 6))
        clear_marks = ttk.Button(marks_bar, text=self.t("editor.clear"), command=self._clear_marks, style="Glide.TButton")
        clear_marks.pack(side="left", padx=(0, 4))
        self._game_controls.append(clear_marks)
        flip = ttk.Button(marks_bar, text=self.t("editor.flip"), command=self._flip_board, style="Glide.TButton")
        flip.pack(side="left")
        self._localized_controls.extend((
            (marks_toggle, "study.marks", False), (clear_marks, "editor.clear", False), (flip, "editor.flip", False),
        ))
        self._lifecycle_widget.bind("<Destroy>", self._destroyed, add="+")
        if not embedded:
            self.window.bind("<Escape>", lambda _: self.window.destroy())
        if place_over_owner:
            place_dialog(self.window, app.root)
            self.window.deiconify()
        self._library()

    def _buttons(self, frame, actions, *, columns, game_controls=False):
        if self.embedded:
            buttons = [self.app._button(frame, self.t(f"study.{key}"), command) for key, command in actions]
            self._localized_controls.extend(
                (button, f"study.{key}", True) for button, (key, _) in zip(buttons, actions, strict=True)
            )
            if game_controls:
                self._game_controls.extend(buttons)
            last_width = 0

            def reflow(event):
                nonlocal last_width
                if event.width == last_width:
                    return
                last_width = event.width
                active = min(columns, max(1, event.width // 145))
                wrap = max(1, event.width // active - 28)
                for column in range(columns):
                    frame.columnconfigure(column, weight=int(column < active), uniform="study-buttons")
                for index, button in enumerate(buttons):
                    row, column = divmod(index, active)
                    button.grid(row=row, column=column, sticky="nsew", padx=2, pady=2)
                    if button.cget("wraplength") != wrap:
                        button.configure(wraplength=wrap, justify="left")

            frame.bind("<Configure>", reflow, add="+")
            return
        for index, (name, command) in enumerate(actions):
            button = ttk.Button(frame, text=self.t(f"study.{name}"), style="Glide.TButton", command=command)
            button.grid(row=index // columns, column=index % columns, sticky="ew", padx=2, pady=2)
            self._localized_controls.append((button, f"study.{name}", False))
            if game_controls:
                self._game_controls.append(button)

    def _message(self, text):
        self._load_feedback = None
        if self.status.winfo_exists():
            self.status.configure(text=str(text))

    def _load_message(self, key):
        self._load_feedback = key
        self.refresh_load_feedback()

    def relabel(self) -> None:
        self.t = self.app.t
        self.board.t = self.t
        for widget, key, clip in self._localized_controls:
            text = self.t(key)
            widget.configure(text=clip_button_text(text) if clip else text)
        self.refresh_load_feedback()
        if self.game is None and self.notes.cget("text"):
            self.notes.configure(text=self.t("study.empty"))

    def refresh_load_feedback(self):
        text = self.app.t("study.load_cancel")
        if self.cancel_load_button.cget("text") != text:
            self.cancel_load_button.configure(text=text)
        if self._load_feedback is not None:
            self.status.configure(text=self.app.t(self._load_feedback))

    def _notify_library_change(self) -> None:
        if self.on_library_change is not None:
            self.on_library_change()

    def _library(self):
        try:
            self.studies = self.store.summaries(text=self.query.get(), archived=self.archived.get(),
                                                favorites=self.favorites.get())
            if self._initial_study_id and all(item.study_id != self._initial_study_id for item in self.studies):
                self.studies = (self.store.get(self._initial_study_id), *self.studies)
            self.study_picker.configure(values=[("★ " if item.favorite else "") + item.title for item in self.studies])
            target_id = self._initial_study_id or (self.study.study_id if self.study else None)
            index = next((i for i, item in enumerate(self.studies) if target_id and item.study_id == target_id), 0)
            self._initial_study_id = None
            if self.studies:
                self.study_picker.current(index)
                self._open_study()
            else:
                self.study_picker.set("")
                self.study = None
                self._refresh_games()
        except _LOCAL_ERRORS as error:
            self.study = None
            self._cancel_load(clear=True)
            self._load_message("study.load_changed" if isinstance(error, StudyConflict) else "study.load_failed")

    def open_study(
        self,
        study_id: str | None = None,
        *,
        game_id: str | None = None,
        node_id: str | None = None,
        incoming: StudyGame | None = None,
        origin: str | None = None,
    ) -> None:
        if incoming is not None:
            self.incoming = incoming
        if origin is not None:
            self.origin = origin
        request = self._load_request
        if (request is not None and request.study_id == study_id and game_id in (None, request.game_id)
                and node_id in (None, request.node_id)):
            return
        if (request is None and study_id is not None and self.study is not None and self.game is not None
                and self.study.study_id == study_id and game_id in (None, self.game.game_id)):
            try:
                current = self.store.get(study_id)
                if self.study.revision == current.revision:
                    if node_id and any(node.node_id == node_id for node in self.game.nodes):
                        self._select(node_id)
                    return
            except StudyConflict:
                pass  # The library path clears the stale selection and shows the conflict.
        self._initial_study_id = study_id
        self._initial_game_id = game_id
        self._initial_node_id = node_id
        self._library()

    def _open_study(self):
        index = combobox_selection(self.study_picker, len(self.studies))
        if index is not None:
            wanted, node_id = self._initial_game_id, self._initial_node_id
            self._initial_game_id = self._initial_node_id = None
            try:
                self.study = self.store.get(self.studies[index].study_id)
            except _LOCAL_ERRORS:
                self.study = None
                self._refresh_games()
                self._load_message("study.load_changed")
                return
            self._undo = None
            self._refresh_games(wanted=wanted, node_id=node_id)

    def _search_games(self):
        from .study_game_search import open_study_game_search

        open_study_game_search(self.app, self.window, self.study.study_id if self.study else None)

    def _new(self):
        name = simpledialog.askstring(self.t("study.new"), self.t("editor.name"), parent=self.window)
        if name:
            try:
                self.study = self.store.create(name)
                self.query.set("")
                self._library()
                self._sync_navigation_route()
                if self.incoming:
                    self._accept_incoming()
                self._notify_library_change()
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _details(self):
        if self.study is None:
            return
        title = simpledialog.askstring(self.t("study.details"), self.t("editor.name"), parent=self.window,
                                       initialvalue=self.study.title)
        if title is None:
            return
        description = simpledialog.askstring(self.t("study.details"), self.t("editor.note"), parent=self.window,
                                             initialvalue=self.study.description)
        if description is None:
            return
        label_text = simpledialog.askstring(self.t("study.details"), self.t("study.tags"), parent=self.window,
                                              initialvalue=", ".join(self.study.tags))
        if label_text is not None:
            self._update(title=title.strip(), description=description,
                         tags=tuple(dict.fromkeys(tag.strip() for tag in label_text.split(",") if tag.strip())))

    def _favorite(self):
        if self.study:
            self._update(favorite=not self.study.favorite)

    def _archive(self):
        if self.study:
            self._update(archived=not self.study.archived)

    def _update(self, **changes):
        try:
            self.study = self.store.update(self.study, **changes)
            self._library()
            self._notify_library_change()
        except _LOCAL_ERRORS as error:
            self._message(error)

    def _delete(self):
        if self.study and messagebox.askyesno(self.t("study.delete"), self.t("study.confirm_delete"),
                                              parent=self.window, default=messagebox.NO):
            try:
                deleted_id = self.study.study_id
                self.store.delete(self.study)
                self.study = None
                self.app.navigation.invalidate_entity("study", deleted_id)
                self._library()
                self._sync_navigation_route()
                self._notify_library_change()
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _duplicate(self):
        if self.study is None:
            return
        title = simpledialog.askstring(self.t("study.duplicate"), self.t("editor.name"), parent=self.window,
                                       initialvalue=self.study.title)
        if title:
            try:
                self.study = self.store.duplicate(self.study, title)
                self._library()
                self._notify_library_change()
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _accept_incoming(self):
        if self.incoming is None:
            return
        if self.study is None:
            self._new()
            return
        self._store_games(self.study, (self.incoming,), self.origin)
        self.incoming = None

    def _import(self, clipboard):
        if self.study is None or self._import_stop is not None:
            return
        try:
            if clipboard:
                source = self.window.clipboard_get()
            else:
                source = filedialog.askopenfilename(parent=self.window, filetypes=[("PGN", "*.pgn")])
                if not source:
                    return
        except tk.TclError as error:
            self._message(error)
            return
        target = self.study
        stop = self._import_stop = Event()
        results = SimpleQueue()
        self._message(self.t("study.importing"))

        def worker():
            try:
                preview = parse_study_pgn(source, cancelled=stop.is_set) if clipboard else read_study_pgn(
                    Path(source), cancelled=stop.is_set,
                )
                results.put(preview)
            except _LOCAL_ERRORS as error:
                results.put(error)

        def poll():
            if stop.is_set() or self._import_stop is not stop:
                return
            try:
                preview = results.get_nowait()
            except Empty:
                self.scope.after(40, poll)
                return
            self._import_stop = None
            if isinstance(preview, Exception):
                self._message(preview)
                return
            detail = self.t("study.import_count", count=len(preview.games))
            if preview.error:
                detail += "\n" + str(preview.error) + "\n" + self.t("study.partial_confirm")
            if preview.warnings:
                detail += "\n" + "\n".join(preview.warnings[:8])
            self._message(detail)
            if preview.games and messagebox.askyesno(self.t("study.import_file"), detail, parent=self.window,
                                                     default=messagebox.NO):
                self._store_games(target, preview.games, "pgn")

        Thread(target=worker, daemon=True, name="study-pgn-import").start()
        self.scope.after(40, poll)

    def _cancel_import(self):
        if self._import_stop is not None:
            self._import_stop.set()
            self._import_stop = None
            self._message(self.t("learning.cancelled"))

    def _store_games(self, target, games, origin):
        try:
            self.study, added = self.store.import_games(target, games, origin=origin)
            self._refresh_games(wanted=added[0] if added else None)
            if self._load_request is None:
                self._message(self.t("study.import_count", count=len(added)))
            self._notify_library_change()
        except _LOCAL_ERRORS as error:
            self._message(error)

    def _refresh_games(self, wanted=None, node_id=None):
        self.games = self.store.games(self.study.study_id) if self.study is not None else ()
        self.game_picker.configure(values=[self._game_title(game) for game in self.games])
        if not self.games:
            self.game_picker.set("")
            self._cancel_analysis()
            self._cancel_load(clear=True)
            self._message("")
            self._render()
            return
        wanted = wanted or self.study.selected_game
        self.game_picker.current(next((i for i, game in enumerate(self.games) if game.game_id == wanted), 0))
        self._open_game(node_id=node_id)

    @staticmethod
    def _game_title(game):
        tags = dict(game.tags)
        return " · ".join(value for value in (tags.get("Event"), tags.get("White"), tags.get("Black"), game.result) if value)

    def _open_game(self, *, node_id=None):
        index = combobox_selection(self.game_picker, len(self.games))
        if index is None or self.app._closed:
            return

        self._resume_request = None
        self._cancel_load(clear=True)
        self._cancel_analysis()
        profile = self.app.db
        game_id = self.games[index].game_id
        if node_id is None and game_id == self.study.selected_game:
            node_id = self.study.selected_node
        request = StudyOpenRequest(profile.path.absolute(), self.study.study_id, game_id,
                                   self.study.revision, node_id)
        self._load_request = request
        stop = self._load_stop = Event()
        queue = self.app._study_tasks()
        shutdown = queue.shutdown_event
        self._load_message("study.loading")
        self.cancel_load_button.grid()
        self._sync_navigation_route()

        def checkpoint():
            if stop.is_set() or shutdown.is_set():
                raise CancelledError()

        def active():
            return (self._load_stop is stop and not self.scope.closed and not self.app._closed
                    and self.app.db is profile)

        def failed(error):
            if active():
                self._cancel_load(clear=True)
                name = "study.load_changed" if isinstance(error, StudyConflict) else "study.load_failed"
                self._load_message(name)

        def complete(result):
            if not active():
                return
            self._load_job = None
            try:
                if self.store.get(request.study_id).revision != request.revision:
                    raise StudyConflict("Study revision changed before display.")
            except _LOCAL_ERRORS as error:
                failed(error)
                return

            self.game, self.node_id = result.game, result.node_id
            self._sync_navigation_route()
            self._render(opened=result)
            rows = iter(result.rows)
            root_label = self.t("study.root")

            def insert_rows():
                if not active():
                    return False
                deadline = perf_counter() + 0.005
                for _ in range(1024):
                    row = next(rows, None)
                    if row is None:
                        try:
                            self._save_selection(result.node_id, revision=request.revision)
                        except _LOCAL_ERRORS as error:
                            failed(error)
                            return False
                        self._sync_tree_selection()
                        self._cancel_load()
                        self._set_game_controls(True)
                        self._message("")
                        return False
                    identity, parent, label = row
                    self.tree.insert(parent or "", "end", iid=identity,
                                     text=label if parent is not None else root_label, open=False)
                    if perf_counter() >= deadline:
                        break
                return True

            self._load_callback = self.scope.after(1, self._step_study_load, 1, insert_rows)

        def submit():
            if not active() or shutdown.is_set():
                return False
            self._load_job = queue.submit(load_study, request, checkpoint, on_done=complete, on_error=failed)
            # A cancelled queued job can occupy a slot until the worker drains it.
            return self._load_job is None

        self._step_study_load(15, submit)

    def _step_study_load(self, delay, step):
        # Schedule via a bound method so the continuation has no self-reference
        # that could retain Tk objects until Python collects cycles on a worker.
        self._load_callback = None
        if step():
            self._load_callback = self.scope.after(delay, self._step_study_load, delay, step)

    def _set_game_controls(self, available):
        for widget in self._game_controls:
            widget.state(("!disabled" if available else "disabled",))

    def _cancel_load(self, *, clear=False, destroying=False):
        if self._load_stop is not None:
            self._load_stop.set()
            self._load_stop = None
        if self._load_job is not None:
            self.app._study_queue.cancel(self._load_job)
            self._load_job = None
        if self._load_callback is not None:
            self.scope.cancel(self._load_callback)
            self._load_callback = None
        self._load_request = None
        if destroying:
            return
        self.cancel_load_button.grid_remove()
        if clear:
            self.game = self.node_id = self._undo = None
            self._set_game_controls(False)
            self._render()

    def _cancel_load_action(self):
        self._cancel_load(clear=True)
        self._load_message("study.load_cancelled")
        self.game_picker.focus_set()

    def suspend_load(self):
        if self._load_request is not None:
            self._resume_request = self._load_request
            self._cancel_load(clear=True)
            self._message("")

    def resume_load(self, study_id=None):
        request = self._resume_request
        if request is None or study_id not in (None, request.study_id):
            return False
        self._resume_request = None
        self.open_study(request.study_id, game_id=request.game_id, node_id=request.node_id)
        return True

    def _save_selection(self, node, *, revision=None):
        expected = self.study.revision if revision is None else revision
        self.store.select(self.study.study_id, self.game.game_id, node, revision=expected)
        self.study = replace(self.study, selected_game=self.game.game_id, selected_node=node)

    def _select(self, node):
        if node != self.node_id:
            self._cancel_analysis()
        self._save_selection(node)
        self.node_id = node
        self._sync_navigation_route()
        self._render()

    def _tree_selected(self, _event):
        chosen = self.tree.selection()
        if self.game is not None and self._load_request is None and chosen and chosen[0] != self.node_id:
            try:
                self._select(chosen[0])
            except _LOCAL_ERRORS as error:
                self._message(error)

    def navigation_route(self):
        if self.study is None:
            return AppRoute(
                WorkspaceArea.STUDY, OpenIntent.INSPECT,
                entity_kind="study-editor", entity_id="library",
            )
        anchor = None
        request = self._load_request or self._resume_request
        if self.game is not None and self.node_id is not None:
            anchor = f"{self.game.game_id}/{self.node_id}"
        elif request is not None and request.study_id == self.study.study_id and request.node_id is not None:
            anchor = f"{request.game_id}/{request.node_id}"
        return AppRoute(
            WorkspaceArea.STUDY, OpenIntent.INSPECT, "study", self.study.study_id,
            anchor, self.study.revision,
        )

    def _sync_navigation_route(self) -> None:
        if not self.embedded:
            return
        route = self.navigation_route()
        current = self.app.navigation.current
        if current.area is WorkspaceArea.STUDY and current.entity_id == route.entity_id:
            self.app.navigation.replace_current(route)
        else:
            self.app.navigation.open(route)

    def _sync_tree(self) -> None:
        game = self.game
        previous = self._rendered_game
        if game is None:
            if self.tree.get_children():
                self.tree.delete(*self.tree.get_children())
            self._notation = {}
            self._tree_structure = None
            self._tree_state_cache.clear()
            self._tree_rules = None
            self._rendered_game = None
            return

        if previous is None or previous.game_id != game.game_id:
            if self.tree.get_children():
                self.tree.delete(*self.tree.get_children())
            self._notation = game.notation()
            self._tree_structure = tuple((node.node_id, node.parent_id, node.move) for node in game.nodes)
            self._tree_state_cache.clear()
            self._tree_rules = game.path(game.root.node_id).replay(historical=True).rules
            for node in game.nodes:
                move_label = " ".join(self._notation.get(node.node_id, ()))
                if node.parent_id is None:
                    move_label = self.t("study.root")
                self.tree.insert(node.parent_id or "", "end", iid=node.node_id, text=move_label, open=False)
            self._rendered_game = game
            return

        structure = tuple((node.node_id, node.parent_id, node.move) for node in game.nodes)
        if structure == self._tree_structure:
            self._rendered_game = game
            return

        previous_nodes = {node.node_id: node for node in previous.nodes}
        current_ids = {node.node_id for node in game.nodes}
        previous_ids = set(previous_nodes)
        removed = previous_ids - current_ids
        for node_id in removed:
            parent_id = previous_nodes[node_id].parent_id
            if parent_id not in removed:
                self.tree.delete(node_id)
        for node_id in removed:
            self._notation.pop(node_id, None)
            self._tree_state_cache.pop(node_id, None)

        added = current_ids - previous_ids
        if added:
            for node in game.nodes:
                if node.node_id not in added:
                    continue
                if node.parent_id is None:
                    label = self.t("study.root")
                else:
                    position = self._tree_state_cache.get(node.parent_id)
                    if position is None:
                        position = game.path(node.parent_id).replay(historical=True)
                    else:
                        position = ChessGame(
                            position, rules=self._tree_rules,
                            adjudicate_forced_capture_draws=False,
                        )
                    state = position.state
                    label = f"{state.fullmove_number}{'.' if state.turn is Color.WHITE else '...'} "
                    label += to_san(state, node.move, position.rules)
                    position.play(node.move)
                    self._tree_state_cache[node.node_id] = position.state
                self._notation[node.node_id] = (label,)
                self.tree.insert(node.parent_id or "", "end", iid=node.node_id, text=label, open=False)

        for parent_id, children in game.children().items():
            for index, child in enumerate(children):
                if (self.tree.parent(child.node_id) != parent_id
                        or self.tree.index(child.node_id) != index):
                    self.tree.move(child.node_id, parent_id, index)
        self._tree_structure = structure
        self._rendered_game = game

    def _sync_tree_selection(self):
        if self.tree.exists(self.node_id) and self.tree.selection() != (self.node_id,):
            self.tree.selection_set(self.node_id)
            self.tree.see(self.node_id)

    def _render(self, *, opened: OpenedStudy | None = None):
        if opened is None:
            self._sync_tree()
        else:
            self._rendered_game = opened.game
            self._tree_structure = opened.structure
            self._notation = dict(opened.notation)
            self._tree_rules = ChessRules()
        if self.game is None:
            self.board.set_position(None, (), None, False)
            self.board.set_annotations((), ())
            self.notes.configure(text=self.t("study.empty"))
            return
        if opened is None:
            self._sync_tree_selection()
            position = self.game.path(self.node_id).replay(historical=True)
            last = position.moves[-1] if position.moves else None
            moves = position.rules.legal_moves(position.state) if position.outcome().status is GameStatus.ACTIVE else ()
            self.board.set_position(position.state, moves, last, position.rules.is_in_check(position.state))
        else:
            self.board.set_position(opened.state, opened.moves, opened.last_move, opened.in_check)
        selected = self._node()
        parsed = parse_board_marks(" ".join(note.text for note in selected.annotations if note.text))
        self.board.set_annotations(parsed.arrows, parsed.squares)
        self.notes.configure(text=" · ".join(note.text if note.text is not None else f"${note.nag}"
                                               for note in selected.annotations)[:1500])

    def _node(self):
        return next(node for node in self.game.nodes if node.node_id == self.node_id)

    def _go(self, direction):
        if self.game is None:
            return
        node = self._node()
        children = self.game.children().get(node.node_id, ())
        target = {"root": self.game.root.node_id, "back": node.parent_id,
                  "next": children[0].node_id if children else None,
                  "end": (self.game.mainline() or (self.game.root,))[-1].node_id}[direction]
        if target:
            self._select(target)

    def _play(self, moves):
        if self.game is None or self._load_request is not None:
            return
        if len(moves) > 1:
            choice = simpledialog.askstring(self.t("promotion.title"), "Q / R / B / N", parent=self.window)
            if not choice:
                return
            moves = tuple(move for move in moves if move.promotion.value == choice.strip().lower())
        if moves:
            changed, node_id = self.game.insert_line(self.node_id, (moves[0],))
            self._edit(changed, node_id)

    def _edit(self, game, node_id, *, recoverable=True):
        if self.game is None or self._load_request is not None:
            return
        try:
            if game == self.game:
                self._select(node_id)
                return
            old, old_node = self.game, self.node_id
            self.study = self.store.save_game(self.study, game, node_id)
            self.game = game
            self._undo = (old, old_node) if recoverable else None
            self._select(node_id)
            self._notify_library_change()
        except _LOCAL_ERRORS as error:
            self._message(error)

    def _recover_edit(self):
        if self._undo:
            self._edit(*self._undo, recoverable=False)

    def _promote(self):
        if self.game and self._node().parent_id:
            self._edit(self.game.move_branch(self.node_id, 0), self.node_id)

    def _delete_branch(self):
        if self.game and self._node().parent_id:
            changed, parent, count = self.game.remove_branch(self.node_id)
            if messagebox.askyesno(self.t("study.branch_delete"), self.t("study.confirm_branch", count=count),
                                    parent=self.window, default=messagebox.NO):
                self._edit(changed, parent)

    def _comment(self):
        if self.game is None:
            return
        node = self._node()
        anchor = AnnotationAnchor.ROOT if node.parent_id is None else AnnotationAnchor.AFTER
        index = next((i for i, note in enumerate(node.annotations) if note.anchor is anchor and note.text is not None), None)
        existing = node.annotations[index].text if index is not None else ""
        marks = parse_board_marks(existing or "")
        initial = update_board_marks(existing or "", (), ())
        text = simpledialog.askstring(
            self.t("study.comment"), self.t("editor.note"), parent=self.window, initialvalue=initial,
        )
        if text is not None:
            notes = list(node.annotations)
            if index is not None:
                notes.pop(index)
            updated = update_board_marks(text, marks.arrows, marks.squares)
            if updated:
                notes.insert(
                    index if index is not None else len(notes),
                    StudyAnnotation(anchor, updated),
                )
            self._edit(self.game.annotate(node.node_id, tuple(notes)), node.node_id)

    def _edit_marks(self):
        if self.game is None:
            return
        node = self._node()
        anchor = AnnotationAnchor.ROOT if node.parent_id is None else AnnotationAnchor.AFTER
        index = next((i for i, note in enumerate(node.annotations) if note.anchor is anchor and note.text is not None), None)
        existing = node.annotations[index].text if index is not None and node.annotations[index].text else ""
        parsed_existing = parse_board_marks(existing)
        initial = " ".join(
            [f"[%cal {','.join(a.encode() for a in parsed_existing.arrows)}]" if parsed_existing.arrows else "",
             f"[%csl {','.join(s.encode() for s in parsed_existing.squares)}]" if parsed_existing.squares else ""]
        ).strip()
        raw = simpledialog.askstring(self.t("study.marks"), "[%cal Ge2e4] [%csl Rd4]", parent=self.window, initialvalue=initial)
        if raw is None:
            return
        parsed = parse_board_marks(raw)
        if parsed.malformed:
            self._message(ValueError(f"Invalid board marks: {', '.join(parsed.malformed)}"))
            return
        updated = update_board_marks(existing, parsed.arrows, parsed.squares)
        notes = list(node.annotations)
        if index is not None:
            notes.pop(index)
        if updated:
            notes.insert(index if index is not None else len(notes), StudyAnnotation(anchor, updated))
        self._edit(self.game.annotate(node.node_id, tuple(notes)), node.node_id)

    def _toggle_mark_mode(self) -> None:
        self.board.set_mark_mode(self.mark_mode_var.get())

    def _flip_board(self) -> None:
        current = self.board._orientation
        self.board.set_orientation("black" if current == "white" else "white")

    def _on_board_mark(self, start_sq: int, end_sq: int) -> None:
        if self.game is None:
            return
        node = self._node()
        anchor = AnnotationAnchor.ROOT if node.parent_id is None else AnnotationAnchor.AFTER
        index = next((i for i, note in enumerate(node.annotations) if note.anchor is anchor and note.text is not None), None)
        existing = node.annotations[index].text if index is not None and node.annotations[index].text else ""
        parsed = parse_board_marks(existing)
        color = MarkColor(self.mark_color_var.get())
        arrows = list(parsed.arrows)
        squares = list(parsed.squares)
        if start_sq == end_sq:
            sq_name = square_name(start_sq)
            exact = SquareMark(color, sq_name)
            if exact in squares:
                squares.remove(exact)
            else:
                squares = [s for s in squares if s.square != sq_name]
                squares.append(exact)
        else:
            s_name, e_name = square_name(start_sq), square_name(end_sq)
            exact = ArrowMark(color, s_name, e_name)
            if exact in arrows:
                arrows.remove(exact)
            else:
                arrows = [a for a in arrows if not (a.start == s_name and a.end == e_name)]
                arrows.append(exact)
        updated = update_board_marks(existing, tuple(arrows), tuple(squares))
        notes = list(node.annotations)
        if index is not None:
            notes.pop(index)
        if updated:
            notes.insert(index if index is not None else len(notes), StudyAnnotation(anchor, updated))
        self._edit(self.game.annotate(node.node_id, tuple(notes)), node.node_id)

    def _clear_marks(self) -> None:
        if self.game is None:
            return
        node = self._node()
        anchor = AnnotationAnchor.ROOT if node.parent_id is None else AnnotationAnchor.AFTER
        index = next((i for i, note in enumerate(node.annotations) if note.anchor is anchor and note.text is not None), None)
        existing = node.annotations[index].text if index is not None and node.annotations[index].text else ""
        updated = update_board_marks(existing, (), ())
        notes = list(node.annotations)
        if index is not None:
            notes.pop(index)
        if updated:
            notes.insert(index if index is not None else len(notes), StudyAnnotation(anchor, updated))
        self._edit(self.game.annotate(node.node_id, tuple(notes)), node.node_id)

    def _nag(self):
        if self.game is None or self._node().parent_id is None:
            return
        node = self._node()
        value = simpledialog.askstring(self.t("study.nag"), "0–255", parent=self.window)
        if value is not None:
            try:
                notes = tuple(note for note in node.annotations if note.nag is None)
                if value.strip():
                    notes += (StudyAnnotation(AnnotationAnchor.AFTER, nag=int(value)),)
                self._edit(self.game.annotate(node.node_id, notes), node.node_id)
            except ValueError as error:
                self._message(error)

    def _order_game(self, delta):
        if self.game:
            try:
                self.study = self.store.order_game(self.study, self.game.game_id, delta)
                self._refresh_games(wanted=self.game.game_id)
                self._notify_library_change()
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _delete_game(self):
        if self.game and messagebox.askyesno(self.t("study.game_delete"), self.t("study.confirm_delete"),
                                             parent=self.window, default=messagebox.NO):
            try:
                self.study = self.store.remove_game(self.study, self.game.game_id)
                self._refresh_games()
                self._notify_library_change()
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _export(self, all_games):
        if self.game is not None:
            destination = filedialog.asksaveasfilename(parent=self.window, defaultextension=".pgn",
                                                       filetypes=[("PGN", "*.pgn")])
            if destination:
                try:
                    games = tuple(self.store.load_game(game.game_id) for game in self.games) if all_games else (self.game,)
                    write_atomic_export(Path(destination), export_study_pgn(games).encode())
                    self._message(self.t("pgn.copied"))
                except _LOCAL_ERRORS as error:
                    self._message(error)

    def _position_editor(self):
        if self.game is not None:
            game = self.game.path(self.node_id).replay(historical=True)
            self.app._open_position_editor(
                game, source=f"study:{self.study.study_id}:{self.game.game_id}:{self.node_id}",
            )

    def _analysis_workspace(self):
        if self.study is None or self.game is None:
            return
        try:
            position = self.game.path(self.node_id).replay(historical=True)
            saved = self.store.analyses(self.game, self.node_id)
            progress = None
            if saved:
                latest = saved[0]
                progress = AnalysisProgress(
                    latest.run_id, JobStatus.COMPLETED, 1, (latest.result,), None,
                )
            view = self.app._desktop.show("analysis")
            if view is None:
                raise RuntimeError("Analysis workspace is unavailable.")
            view.set_study_position(
                position,
                study_id=self.study.study_id,
                study_title=self.study.title,
                game_id=self.game.game_id,
                node_id=self.node_id,
                revision=self.study.revision,
                progress=progress,
            )
        except _LOCAL_ERRORS as error:
            self._message(error)

    def _analyze(self):
        if self.game is None or self._job is not None:
            return
        path, node_id, game = self.game.path(self.node_id), self.node_id, self.game
        budget = simpledialog.askinteger(self.t("study.analyze"), self.t("study.budget"), parent=self.window,
                                         minvalue=1, maxvalue=5000, initialvalue=150)
        if budget is None:
            return
        count = simpledialog.askinteger(self.t("study.analyze"), "MultiPV", parent=self.window,
                                        minvalue=1, maxvalue=8, initialvalue=3)
        if count is None:
            return
        try:
            request = AnalysisRequest(str(uuid4()), path.initial_fen, path.moves, movetime_ms=budget, multipv=count)
            job = self._job = self.app._approved_analysis_service().start(request)
            self._message(self.t("learning.validating"))
        except _LOCAL_ERRORS as error:
            self._message(error)
            return

        def poll():
            if self._job is not job or self.node_id != node_id:
                return
            progress = job.progress()
            if progress.status is JobStatus.RUNNING:
                self.scope.after(50, poll)
                return
            self._job = None
            try:
                if progress.status is JobStatus.COMPLETED:
                    self.store.save_analysis(game, node_id, progress)
                    self._show_analysis(progress)
                else:
                    self._message(progress.error or progress.status.value)
            except _LOCAL_ERRORS as error:
                self._message(error)

        self.scope.after(50, poll)

    def _show_analysis(self, progress):
        dialog = AnalysisDialog(self.window, self.t, progress, self.app.theme.acetate)
        modal_session.wait_modal(self.window, dialog.window)

    def _saved_analysis(self):
        if self.game is not None:
            try:
                rows = self.store.analyses(self.game, self.node_id)
                if rows:
                    latest = rows[0]
                    self._show_analysis(AnalysisProgress(latest.run_id, JobStatus.COMPLETED, 1, (latest.result,), None))
                else:
                    self._message(self.t("study.no_analysis"))
            except _LOCAL_ERRORS as error:
                self._message(error)

    def _use_pv(self):
        if self.game is None:
            return
        try:
            analyses = self.store.analyses(self.game, self.node_id)
            if analyses and analyses[0].result.lines:
                line = analyses[0].result.lines[0]
                if messagebox.askyesno(self.t("study.use_pv"), " ".join(move.to_uci() for move in line.moves),
                                       parent=self.window, default=messagebox.NO):
                    game, node_id = self.game.insert_line(self.node_id, line.moves)
                    self._edit(game, node_id)
        except _LOCAL_ERRORS as error:
            self._message(error)

    def _learn(self):
        if self.game:
            self.app._create_position_mate(self.game.path(self.node_id),
                                          ExerciseSource(
                                              "study", self.game.game_id, self.node_id,
                                              self.study.revision,
                                          ),
                                          on_saved=self.app.open_training)

    def _cancel_analysis(self):
        if self._job is not None:
            self._job.cancel()
            self._job = None

    def _destroyed(self, event):
        if event.widget is self._lifecycle_widget:
            self._cancel_load(destroying=True)
            if self._import_stop is not None:
                self._import_stop.set()
            self._cancel_analysis()
