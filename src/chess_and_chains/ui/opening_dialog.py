"""Opening Lab and Personal Repertoire dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from glide_shell import modal_session, window_lifetime

from ..chess import ChessGame, Color, GameState, Move, parse_fen, to_fen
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
        self._observations = self.db.repertoires.explorer_observations(studies_repo=self.db.studies)
        self._view: OpeningExplorerView | None = None

        if embedded:
            if parent is None:
                raise ValueError("An embedded Opening Lab requires a parent widget.")
            w = parent
            frame = ttk.Frame(parent, padding=10, style="Glide.TFrame")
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
            frame = ttk.Frame(w, padding=10, style="Glide.TFrame")
            frame.grid(sticky="nsew")
        self.frame = frame
        frame.rowconfigure(2, weight=1)
        frame.columnconfigure(0, weight=2)
        frame.columnconfigure(1, weight=2)

        top = ttk.Frame(frame, style="Glide.TFrame")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.source_var = tk.StringVar(w, value="all")
        self.source_box = ttk.Combobox(
            top, state="readonly", width=18, textvariable=self.source_var,
            values=("all", "played", "studies", "repertoire"), style="Glide.TCombobox",
        )
        self.source_box.pack(side="left", padx=(0, 6))
        self.source_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        ttk.Button(top, text=self.t("opening.root"), command=self._go_root).pack(side="left", padx=2)
        ttk.Button(top, text=self.t("opening.back"), command=self._go_back).pack(side="left", padx=2)

        self.rep_picker = ttk.Combobox(top, state="readonly", width=26, style="Glide.TCombobox")
        self.rep_picker.pack(side="left", fill="x", expand=True, padx=6)
        self.rep_picker.bind("<<ComboboxSelected>>", lambda _: self._select_repertoire())

        rep_bar = ttk.Frame(frame, style="Glide.TFrame")
        rep_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        for text_key, handler in (
            ("opening.rep_new", self._new_repertoire),
            ("opening.rep_dup", self._duplicate_repertoire),
            ("opening.rep_del", self._delete_repertoire),
            ("opening.rep_export", self._export_repertoire),
            ("opening.rep_train", self._train_repertoire),
        ):
            ttk.Button(rep_bar, text=self.t(text_key), command=handler).pack(side="left", padx=2)

        self.board = BoardCanvas(
            frame, self._on_board_move, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
            artwork=app.board._artwork, translator=self.t, theme=app.theme,
        )
        self.board.configure(width=360, height=360)
        self.board.set_orientation(app.orientation)
        self.board.grid(row=2, column=0, sticky="nw", padx=(0, 8))

        right = ttk.Frame(frame, style="Glide.TFrame")
        right.grid(row=2, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self.header_label = ttk.Label(right, style="Glide.TLabel", wraplength=400)
        self.header_label.grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.move_tree = ttk.Treeview(
            right, columns=("san", "played", "wdl", "share", "study", "rep"),
            show="headings", selectmode="browse", height=10,
        )
        for col, title, width in (
            ("san", "Move", 64),
            ("played", "Played", 56),
            ("wdl", "W/D/L/?", 90),
            ("share", "Share", 56),
            ("study", "Study", 52),
            ("rep", "Repertoire", 110),
        ):
            self.move_tree.heading(col, text=title)
            self.move_tree.column(col, width=width, anchor="w")
        self.move_tree.grid(row=1, column=0, sticky="nsew")
        self.move_tree.bind("<Double-1>", lambda _: self._follow_selected_move())

        actions = ttk.Frame(right, style="Glide.TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=4)
        for text_key, handler in (
            ("opening.rep_add_main", lambda: self._add_selected_to_rep(RepertoireRole.OWN_MAIN)),
            ("opening.rep_add_alt", lambda: self._add_selected_to_rep(RepertoireRole.OWN_ALT)),
            ("opening.rep_add_opp", lambda: self._add_selected_to_rep(RepertoireRole.OPPONENT_EXPECTED)),
            ("opening.rep_remove_edge", self._remove_selected_edge),
            ("opening.open_source", self._open_selected_source),
        ):
            ttk.Button(actions, text=self.t(text_key), command=handler).pack(side="left", padx=2)

        self.status = ttk.Label(frame, style="Glide.TLabel", wraplength=720)
        self.status.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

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

    def _load_repertoires(self, *, repertoire_id: str | None = None) -> None:
        self._repertoires = self.db.repertoires.summaries(limit=100, selected_id=repertoire_id)
        self.rep_picker["values"] = [f"{item.title} ({item.color.value}, {item.edge_count})" for item in self._repertoires]
        if self.repertoire is not None:
            ids = [item.repertoire_id for item in self._repertoires]
            if self.repertoire.metadata.repertoire_id in ids:
                self.rep_picker.current(ids.index(self.repertoire.metadata.repertoire_id))
            else:
                self.repertoire = None

    def _select_repertoire(self) -> None:
        idx = self.rep_picker.current()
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
            source_filter=self.source_var.get(),
            max_plies=DEFAULT_OPENING_MAX_PLIES,
        )
        names = ", ".join(self._view.opening_names) if self._view.opening_names else self.t("opening.unknown_name")
        self.header_label.configure(
            text=f"{names} · Played denominator: {self._view.played_denominator} · Sources: {self._view.total_matching_games}"
        )
        for item in self.move_tree.get_children():
            self.move_tree.delete(item)
        for stat in self._view.moves:
            share_text = f"{stat.played_share * 100:.0f}%" if stat.played_share is not None else "—"
            wdl_text = f"{stat.played_wins_white}/{stat.played_draws}/{stat.played_wins_black}/{stat.played_unknown}"
            rep_text = ", ".join(role.value for role in stat.repertoire_roles) or "—"
            self.move_tree.insert(
                "", "end", iid=stat.uci,
                values=(stat.san, stat.played_games, wdl_text, share_text, stat.study_variants, rep_text),
            )
        if not self._view.moves:
            self.status.configure(text=self.t("opening.no_moves"))
        else:
            self.status.configure(text=f"Key: {self._view.position_key[:24]}… · Path plies: {len(self.path.moves)}")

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
        is_black = messagebox.askyesno(self.t("opening.rep_new"), "Create repertoire for Black? (No = White)", parent=self.window)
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
        try:
            deleted_id = self.repertoire.metadata.repertoire_id
            self.db.repertoires.delete(self.repertoire)
            self.repertoire = None
            self.app.navigation.invalidate_entity("repertoire", deleted_id)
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
            self.status.configure(text=f"Exported to {path}")
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _add_selected_to_rep(self, role: RepertoireRole) -> None:
        if self.repertoire is None:
            self.status.configure(text="Select or create a repertoire first.")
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
                self.status.configure(text="No own repertoire moves at this position.")
                return
            saved = self.db.save_personal_exercise(exercise)
            self.status.configure(text=f"Saved repertoire exercise rev {saved.revision}.")
        except _LOCAL_ERRORS as error:
            self.status.configure(text=str(error))

    def _open_selected_source(self) -> None:
        if self._view is None or not self._view.sources:
            return
        ref = self._view.sources[0]
        if ref.kind is OpeningSourceKind.PLAYED and ref.source_id.startswith("game:"):
            game_id = int(ref.source_id.split(":", 1)[1])
            saved = self.db.load_game(game_id)
            self.window.destroy()
            self.app._open_saved_replay(saved)
        elif ref.kind in (OpeningSourceKind.STUDY_GAME, OpeningSourceKind.STUDY_VARIANT):
            self.window.destroy()
            self.app._open_studies()
