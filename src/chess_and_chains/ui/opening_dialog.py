"""Opening Lab and Personal Repertoire dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, simpledialog, ttk

from glide_shell import modal_session, window_lifetime

from ..chess import ChessGame, Color, Move, parse_fen, to_fen, to_san
from ..chess.openings import (
    DEFAULT_OPENING_MAX_PLIES,
    OpeningExplorerView,
    OpeningSourceKind,
    RepertoireGraph,
    RepertoireRole,
    explore_opening_position,
    repertoire_exercise,
)
from ..chess.position_identity import PositionPath
from ..storage import StorageError
from ..storage.exchange import write_atomic_export
from .board import BoardCanvas
from .pieces import OwnerSvgPieces
from .glide_views import WORKSPACE_MARGIN, workspace_card
from .studio_actions import StudioActionRows, fit_studio_label
from .theme import StyledButton
from .tk_compat import combobox_index, relabel_combobox

_LOCAL_ERRORS = (ValueError, StorageError, sqlite3.Error, RuntimeError, OSError, KeyError)


class OpeningLabDialog:
    def __init__(
        self,
        app,
        *,
        focus_repertoire: bool = False,
        repertoire_id: str | None = None,
        parent: tk.Misc | None = None,
        embedded: bool = False,
    ):
        self.app = app
        self.t = app.t
        self.db = app.db
        self.embedded = embedded
        self.path = PositionPath(to_fen(ChessGame().initial_state), ())
        self.repertoire: RepertoireGraph | None = None
        self._repertoires = ()
        self._move_stats = {}
        self._source_refs = ()
        self._observations = self.db.repertoires.explorer_observations(studies_repo=self.db.studies)
        self._view: OpeningExplorerView | None = None

        if embedded:
            if parent is None:
                raise ValueError("An embedded Opening Lab requires a parent widget.")
            w = parent
            frame = ttk.Frame(parent, padding=(WORKSPACE_MARGIN, 0, WORKSPACE_MARGIN, WORKSPACE_MARGIN), style="Glide.Window.TFrame")
            frame.grid(sticky="nsew")
            self.window = frame
            self.scope = window_lifetime.scope_for(frame)
        else:
            w = self.window = modal_session.create_dialog(
                app.root, self.t("opening.title"), background=app.theme.acetate,
                transient=bool(app.root.winfo_viewable()),
            )
            self.scope = window_lifetime.scope_for(w)
            w.columnconfigure(0, weight=1)
            w.rowconfigure(0, weight=1)
            frame = ttk.Frame(w, padding=(WORKSPACE_MARGIN, 0, WORKSPACE_MARGIN, WORKSPACE_MARGIN), style="Glide.Window.TFrame")
            frame.grid(sticky="nsew")
        self.frame = frame
        frame.columnconfigure(0, weight=1)
        self.controls = workspace_card(frame, app, "opening-controls", compact=True)
        self.controls.grid(row=0, column=0, sticky="ew", pady=(0, WORKSPACE_MARGIN))
        tools = self.controls.body
        tools.columnconfigure(0, weight=1)
        self.title = ttk.Label(tools, text=self.t("opening.title"), style="Workspace.Title.TLabel")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        top = ttk.Frame(tools, style="Glide.Paper.TFrame")
        top.grid(row=1, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self._source_filter_ids = ("all", "played", "studies", "repertoire")
        self.source_var = tk.StringVar(w, value=self.t("opening.source_all"))
        self.source_box = ttk.Combobox(
            top, state="readonly", width=18, textvariable=self.source_var,
            values=tuple(self.t(f"opening.source_{key}") for key in self._source_filter_ids),
            style="Glide.TCombobox",
        )
        self.source_box.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.source_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        self.root_button = StyledButton(top, text=self.t("opening.root"), command=self._go_root)
        self.root_button.grid(row=0, column=2, padx=4)
        self.back_button = StyledButton(top, text=self.t("opening.back"), command=self._go_back)
        self.back_button.grid(row=0, column=3)

        self.rep_picker = ttk.Combobox(top, state="readonly", width=8, style="Glide.TCombobox")
        self.rep_picker.grid(row=0, column=1, sticky="ew")
        self.rep_picker.bind("<<ComboboxSelected>>", lambda _: self._select_repertoire())

        self.rep_bar = rep_bar = StudioActionRows(tools, self.t, (
            ("opening.rep_new", self._new_repertoire),
            ("opening.rep_dup", self._duplicate_repertoire),
            ("opening.rep_del", self._delete_repertoire),
            ("opening.rep_export", self._export_repertoire),
            ("opening.rep_train", self._train_repertoire),
            ("opening.priority_up", lambda: self._set_selected_priority(-1)),
            ("opening.priority_down", lambda: self._set_selected_priority(1)),
        ))
        rep_bar.grid(row=2, column=0, sticky="ew", pady=(8, 0))

        pair = ttk.Frame(frame, style="Glide.Window.TFrame")
        pair.grid(row=1, column=0, sticky="ew")
        pair.columnconfigure((0, 1), weight=1, uniform="panes")
        self.board_card = workspace_card(pair, app, "opening-board", compact=True)
        self.catalog = workspace_card(pair, app, "opening-catalog", compact=True)
        self.surfaces = (self.controls, self.board_card, self.catalog)
        self.board_card.grid(row=0, column=0, sticky="new", padx=(0, WORKSPACE_MARGIN // 2))
        self.catalog.grid(row=0, column=1, sticky="new", padx=(WORKSPACE_MARGIN // 2, 0))

        def layout(event):
            stacked = event.width < self.catalog.context.tokens.two_column_min_width
            self.board_card.grid_configure(columnspan=2 if stacked else 1,
                                           padx=0 if stacked else (0, WORKSPACE_MARGIN // 2))
            self.catalog.grid_configure(row=int(stacked), column=0 if stacked else 1,
                                        columnspan=2 if stacked else 1,
                                        pady=(WORKSPACE_MARGIN if stacked else 0, 0),
                                        padx=0 if stacked else (WORKSPACE_MARGIN // 2, 0))

        pair.bind("<Configure>", layout, add="+")
        self.board = BoardCanvas(
            self.board_card.body, self._on_board_move_requested, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
            artwork=app.board._artwork, translator=self.t, theme=app.theme,
        )
        self.board.configure(width=1, height=280)
        self.board.set_orientation(app.orientation)
        self.board.pack(fill="x")
        self.board.bind("<Configure>", self._size_board, add="+")
        right = self.catalog.body
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self.header_label = ttk.Label(right, style="Glide.Paper.TLabel", wraplength=400)
        self.header_label.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        fit_studio_label(self.header_label, right)

        self.move_tree = ttk.Treeview(
            right, columns=("san", "played", "wdl", "share", "study", "rep"),
            show="headings", selectmode="browse", height=10,
        )
        self._columns = (
            ("san", "opening.column_move", 64),
            ("played", "opening.column_played", 56),
            ("wdl", "opening.column_wdl", 90),
            ("share", "opening.column_share", 56),
            ("study", "opening.column_studies", 52),
            ("rep", "opening.column_repertoire", 110),
        )
        self._size_columns()
        self.move_tree.grid(row=1, column=0, sticky="nsew")
        tree_scroll = ttk.Scrollbar(right, orient="horizontal", command=self.move_tree.xview)
        tree_scroll.grid(row=2, column=0, sticky="ew")
        vertical = ttk.Scrollbar(right, orient="vertical", command=self.move_tree.yview)
        vertical.grid(row=1, column=1, sticky="ns")
        self.move_tree.configure(xscrollcommand=tree_scroll.set, yscrollcommand=vertical.set)
        self.move_tree.bind("<Double-1>", lambda _: self._follow_selected_move())
        self.move_tree.bind("<<TreeviewSelect>>", lambda _: self._show_move_sources())

        self.repertoire_actions = repertoire_actions = StudioActionRows(right, self.t, (
            ("opening.rep_add_main", lambda: self._add_selected_to_rep(RepertoireRole.OWN_MAIN)),
            ("opening.rep_add_alt", lambda: self._add_selected_to_rep(RepertoireRole.OWN_ALT)),
            ("opening.rep_add_opp", lambda: self._add_selected_to_rep(RepertoireRole.OPPONENT_EXPECTED)),
            ("opening.rep_remove_edge", self._remove_selected_edge),
            ("opening.open_source", self._open_selected_source),
        ))
        repertoire_actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.open_source_button = repertoire_actions.buttons[-1]
        self.open_source_button.state(("disabled",))

        source_picker = ttk.Frame(right, style="Glide.Paper.TFrame")
        source_picker.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        source_picker.columnconfigure(0, weight=1)
        self.related_source_label = ttk.Label(
            source_picker, text=self.t("opening.related_source"), style="Glide.Paper.TLabel",
        )
        self.related_source_label.grid(row=0, column=0, sticky="w")
        self.related_source_var = tk.StringVar(w)
        self.related_source_box = ttk.Combobox(
            source_picker, state="disabled", width=1, textvariable=self.related_source_var,
            style="Glide.TCombobox",
        )
        self.related_source_box.grid(row=1, column=0, sticky="ew")

        self.status = ttk.Label(right, style="Glide.Paper.TLabel", wraplength=240)
        self.status.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        fit_studio_label(self.status, right)

        self._load_repertoires(repertoire_id=repertoire_id)
        if repertoire_id is not None:
            ids = [item.repertoire_id for item in self._repertoires]
            if repertoire_id in ids:
                self.rep_picker.current(ids.index(repertoire_id))
                self._select_repertoire()
        if focus_repertoire and self._repertoires and self.repertoire is None:
            self.rep_picker.current(0)
            self._select_repertoire()
        self._refresh()
        if not embedded:
            modal_session.remember_focus(w, app.root)

    def _size_board(self, event) -> None:
        height = max(220, min(520, event.width))
        if int(self.board["height"]) != height:
            self.board.configure(height=height)

    def _size_columns(self) -> None:
        heading_font = ttk.Style(self.move_tree).lookup("Treeview.Heading", "font") or "TkHeadingFont"
        font = tkfont.Font(root=self.move_tree, font=heading_font)
        for column, key, minimum in self._columns:
            text = self.t(key)
            width = max(minimum, font.measure(text) + 2 * WORKSPACE_MARGIN + 12)
            self.move_tree.heading(column, text=text, anchor="w")
            self.move_tree.column(column, width=width, minwidth=width,
                                  anchor="e" if column in {"played", "share", "study"} else "w", stretch=False)

    def relabel(self) -> None:
        self.t = self.app.t
        self.board.t = self.t
        self.root_button.configure(text=self.t("opening.root"))
        self.back_button.configure(text=self.t("opening.back"))
        self.related_source_label.configure(text=self.t("opening.related_source"))
        self.rep_bar.relabel(self.t)
        self.repertoire_actions.relabel(self.t)
        self._size_columns()
        relabel_combobox(self.source_box, tuple(self.t(f"opening.source_{key}") for key in self._source_filter_ids))
        relabel_combobox(self.rep_picker, self._repertoire_labels())
        for move, stat in self._move_stats.items():
            self.move_tree.set(move, "rep", self._repertoire_move_label(stat))
        self._show_move_sources(preserve_selection=True)
        self._render_path()

    def _source_filter(self) -> str:
        index = combobox_index(self.source_box)
        return self._source_filter_ids[index] if 0 <= index < len(self._source_filter_ids) else "all"

    def _load_repertoires(self, *, repertoire_id: str | None = None) -> None:
        self._repertoires = self.db.repertoires.summaries(limit=100, selected_id=repertoire_id)
        self.rep_picker["values"] = self._repertoire_labels()
        if self.repertoire is not None:
            ids = [item.repertoire_id for item in self._repertoires]
            if self.repertoire.metadata.repertoire_id in ids:
                self.rep_picker.current(ids.index(self.repertoire.metadata.repertoire_id))
            else:
                self.repertoire = None

    def _repertoire_labels(self) -> tuple[str, ...]:
        return tuple(f"{item.title} ({self.app._side(item.color)}, {item.edge_count})"
                     for item in self._repertoires)

    def _select_repertoire(self) -> None:
        idx = combobox_index(self.rep_picker)
        if 0 <= idx < len(self._repertoires):
            self.repertoire = self.db.repertoires.load(self._repertoires[idx].repertoire_id)
            self.board.set_orientation("white" if self.repertoire.metadata.color is Color.WHITE else "black")
            self._refresh()

    def _refresh(self) -> None:
        self._observations = self.db.repertoires.explorer_observations(studies_repo=self.db.studies)
        game = self.path.replay(historical=True)
        last = game.moves[-1] if game.moves else None
        self.board.set_position(game.state, game.rules.legal_moves(game.state), last, game.rules.is_in_check(game.state))
        self._view = explore_opening_position(
            self._observations,
            self.path,
            repertoire=self.repertoire,
            source_filter=self._source_filter(),
            max_plies=DEFAULT_OPENING_MAX_PLIES,
        )
        self._move_stats = {stat.uci: stat for stat in self._view.moves}
        for item in self.move_tree.get_children():
            self.move_tree.delete(item)
        for stat in self._view.moves:
            share_text = f"{stat.played_share * 100:.0f}%" if stat.played_share is not None else "—"
            wdl_text = f"{stat.played_wins_white}/{stat.played_draws}/{stat.played_wins_black}/{stat.played_unknown}"
            rep_text = self._repertoire_move_label(stat)
            self.move_tree.insert(
                "", "end", iid=stat.uci,
                values=(stat.san, stat.played_games, wdl_text, share_text, stat.study_variants, rep_text),
            )
        self._show_move_sources()
        self._render_path()

    def _repertoire_move_label(self, stat) -> str:
        text = ", ".join(self.t(f"opening.role.{role.value}") for role in stat.repertoire_roles) or "—"
        if stat.repertoire_priority is not None:
            text += " · " + self.t("opening.priority_value", value=stat.repertoire_priority)
        return text

    def _render_path(self) -> None:
        names = ", ".join(self._view.opening_names) if self._view.opening_names else self.t("opening.unknown_name")
        self.header_label.configure(text=f"{names} · " + self.t(
            "opening.local_sample", played=self._view.played_denominator,
            sources=self._view.total_matching_games,
        ))
        self.status.configure(text=self.t(
            "opening.path",
            moves=self._path_notation() or self.t("opening.path_start"),
        ))
        if not self._view.moves:
            self.status.configure(text=self.status.cget("text") + "\n" + self.t("opening.no_moves"))

    def _path_notation(self) -> str:
        game = ChessGame(parse_fen(self.path.initial_fen), adjudicate_forced_capture_draws=False)
        tokens = []
        for move in self.path.moves:
            state = game.state
            san = to_san(state, move, game.rules)
            if state.turn is Color.WHITE:
                tokens.append(f"{state.fullmove_number}. {san}")
            elif not tokens:
                tokens.append(f"{state.fullmove_number}... {san}")
            else:
                tokens.append(san)
            game.play(move)
        return " ".join(tokens)

    def _show_move_sources(self, *, preserve_selection: bool = False) -> None:
        previous = combobox_index(self.related_source_box) if preserve_selection else 0
        selection = self.move_tree.selection()
        stat = self._move_stats.get(selection[0]) if selection else None
        # Selection, not widget existence, determines which actions are available.
        active = self.repertoire is not None
        edge = active and stat is not None and any(
            item.move_uci == stat.uci for item in self.repertoire.edges_from(self._view.position_key)
        )
        for button in self.rep_bar.buttons[1:5]:
            button.state(("!disabled" if active else "disabled",))
        for button in self.rep_bar.buttons[5:] + self.repertoire_actions.buttons[3:4]:
            button.state(("!disabled" if edge else "disabled",))
        for button in self.repertoire_actions.buttons[:3]:
            button.state(("!disabled" if active and stat is not None else "disabled",))
        self._source_refs = stat.source_refs if stat is not None else ()
        labels = tuple(
            f"{self.t(f'opening.kind.{ref.kind.value}')}: {ref.label[:120]}"
            for ref in self._source_refs
        )
        self.related_source_box.configure(values=labels)
        if labels:
            self.related_source_box.state(("!disabled",))
            self.related_source_box.current(previous if 0 <= previous < len(labels) else 0)
            self.open_source_button.state(("!disabled",))
        else:
            self.related_source_var.set("")
            self.related_source_box.state(("disabled",))
            self.open_source_button.state(("disabled",))

    def _on_board_move_requested(self, candidates: tuple[Move, ...]) -> None:
        if len(candidates) > 1:
            original_path = self.path
            choice = simpledialog.askstring(self.t("promotion.title"), "Q / R / B / N", parent=self.window)
            if choice is None or self.path != original_path:
                return
            candidates = tuple(
                move for move in candidates
                if move.promotion is not None and move.promotion.value == choice.strip().lower()
            )
        if candidates:
            self._on_board_move(candidates[0])

    def _on_board_move(self, move: Move) -> None:
        self.path = PositionPath(self.path.initial_fen, (*self.path.moves, move))
        self._refresh()

    def _follow_selected_move(self) -> None:
        selection = self.move_tree.selection()
        if not selection:
            return
        move = Move.from_uci(selection[0])
        self._on_board_move(move)

    def _go_root(self) -> None:
        self.path = PositionPath(self.path.initial_fen, ())
        self._refresh()

    def _go_back(self) -> None:
        if self.path.moves:
            self.path = PositionPath(self.path.initial_fen, self.path.moves[:-1])
            self._refresh()

    def _new_repertoire(self) -> None:
        title = simpledialog.askstring(self.t("opening.rep_new"), self.t("opening.rep_new"), parent=self.window)
        if not title or not title.strip():
            return
        is_black = messagebox.askyesno(
            self.t("opening.rep_new"), self.t("opening.rep_black_question"), parent=self.window,
        )
        color = Color.BLACK if is_black else Color.WHITE
        try:
            self.repertoire = self.db.repertoires.create(title.strip(), color)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _duplicate_repertoire(self) -> None:
        if self.repertoire is None:
            return
        try:
            self.repertoire = self.db.repertoires.duplicate(self.repertoire.metadata.repertoire_id)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _delete_repertoire(self) -> None:
        if self.repertoire is None:
            return
        if not messagebox.askyesno(
            self.t("opening.rep_del"),
            self.t("opening.rep_delete_confirm", title=self.repertoire.metadata.title),
            parent=self.window,
            default=messagebox.NO,
        ):
            return
        try:
            deleted_id = self.repertoire.metadata.repertoire_id
            self.db.repertoires.delete(self.repertoire)
            self.repertoire = None
            self.app.navigation.invalidate_entity("repertoire", deleted_id)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _set_selected_priority(self, direction: int) -> None:
        if self.repertoire is None or self._view is None:
            return
        selection = self.move_tree.selection()
        if not selection:
            return
        edge = next(
            (
                item for item in self.repertoire.edges_from(self._view.position_key)
                if item.move_uci == selection[0]
            ),
            None,
        )
        if edge is None:
            return
        try:
            updated = self.repertoire.reorder_edge(edge.edge_id, direction)
            if updated is self.repertoire:
                self.status.configure(text=self.t("opening.priority_boundary"))
                return
            self.repertoire = self.db.repertoires.save(updated)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _export_repertoire(self) -> None:
        if self.repertoire is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self.window, defaultextension=".pgn", filetypes=[("PGN", "*.pgn")],
        )
        if not path:
            return
        try:
            write_atomic_export(path, self.repertoire.export_pgn())
            self.status.configure(text=self.t("opening.rep_exported", path=path))
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _add_selected_to_rep(self, role: RepertoireRole) -> None:
        if self.repertoire is None:
            self.status.configure(text=self.t("opening.rep_select_or_create"))
            return
        selection = self.move_tree.selection()
        if not selection:
            return
        try:
            state = self.path.replay(historical=True).state
            updated, _ = self.repertoire.add_move(state, Move.from_uci(selection[0]), role)
            self.repertoire = self.db.repertoires.save(updated)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _remove_selected_edge(self) -> None:
        if self.repertoire is None:
            return
        selection = self.move_tree.selection()
        if not selection:
            return
        uci = selection[0]
        state = self.path.replay(historical=True).state
        from ..chess.position_identity import opening_position_key
        key = opening_position_key(state)
        matching = [edge for edge in self.repertoire.edges_from(key) if edge.move_uci == uci]
        if not matching:
            return
        try:
            updated = self.repertoire.remove_edge(matching[0].edge_id)
            self.repertoire = self.db.repertoires.save(updated)
            self._load_repertoires()
            self._refresh()
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _train_repertoire(self) -> None:
        if self.repertoire is None:
            return
        try:
            exercise = repertoire_exercise(self.repertoire, self.path, revision=self.repertoire.metadata.revision)
            if exercise is None:
                self.status.configure(text=self.t("opening.no_training_moves"))
                return
            saved = self.db.save_personal_exercise(exercise)
            self.app.open_training()
            if not self.app._start_personal_exercise_training(saved):
                self.status.configure(text=self.t("opening.training_saved_not_started"))
                return
            self.status.configure(text=self.t("opening.training_started"))
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _open_selected_source(self) -> None:
        index = combobox_index(self.related_source_box)
        if not 0 <= index < len(self._source_refs):
            return
        ref = self._source_refs[index]
        if ref.kind is OpeningSourceKind.PLAYED and ref.source_id.startswith("game:"):
            try:
                game_id = int(ref.source_id.split(":", 1)[1])
                saved = self.db.load_game(game_id)
            except (ValueError, KeyError, StorageError, sqlite3.Error) as error:
                self.status.configure(text=str(error))
                return
            if not self.embedded:
                self.window.destroy()
            self.app._open_saved_replay(saved)
        elif ref.kind in (OpeningSourceKind.STUDY_GAME, OpeningSourceKind.STUDY_VARIANT):
            parts = ref.source_id.split(":", 2)
            if len(parts) != 3 or parts[0] != "study":
                self.status.configure(text=self.t("opening.source_unavailable"))
                return
            _kind, game_id, node_id = parts
            try:
                study = self.db.studies.find_game(game_id)
                game = self.db.studies.load_game(game_id) if study is not None else None
            except _LOCAL_ERRORS as error:
                self.status.configure(text=str(error))
                return
            if study is None or game is None or node_id not in {node.node_id for node in game.nodes}:
                self.status.configure(text=self.t("opening.source_unavailable"))
                return
            if not self.embedded:
                self.window.destroy()
            self.app.open_study_workspace(
                study.study_id, game_id=game_id, node_id=node_id, origin="opening",
            )
        elif ref.kind is OpeningSourceKind.REPERTOIRE:
            self.app._open_opening_lab(focus_repertoire=True, repertoire_id=ref.source_id)
