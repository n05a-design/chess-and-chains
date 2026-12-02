"""Endgame Lab dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from glide_shell import modal_session, window_lifetime

from ..application.commands import CommandContext, CommandId, CommandStatus
from ..chess import ChessGame, parse_fen, to_fen
from ..chess.endgames import (
    LOCAL_ENDGAME_FIXTURES,
    EndgameCategory,
    EndgameEvidence,
    EndgameGoal,
    LocalEndgamePosition,
    assess_endgame_position,
    build_endgame_collection,
)
from ..chess.position_identity import PositionPath
from ..chess.studies import StudyGame
from ..engines.analysis import AnalysisMode
from .board import BoardCanvas
from .pieces import OwnerSvgPieces


class EndgameLabDialog:
    def __init__(
        self,
        app,
        *,
        initial_fen: str | None = None,
        parent: tk.Misc | None = None,
        embedded: bool = False,
    ):
        self.app = app
        self.t = app.t
        self.db = app.db
        self.embedded = embedded
        self._extra_items: tuple[LocalEndgamePosition, ...] = ()
        if initial_fen is not None:
            self._extra_items = (self._snapshot_from_fen(initial_fen),)
        self._items = ()
        self._selected: LocalEndgamePosition | None = None

        if embedded:
            if parent is None:
                raise ValueError("An embedded Endgame Lab requires a parent widget.")
            w = parent
            container = ttk.Frame(parent, style="Glide.TFrame")
            container.grid(sticky="nsew")
            self.window = container
            self.scope = window_lifetime.scope_for(container)
        else:
            w = self.window = modal_session.create_dialog(
                app.root, self.t("endgame.title"), background=app.theme.acetate,
                transient=bool(app.root.winfo_viewable()),
            )
            self.scope = window_lifetime.scope_for(w)
            w.columnconfigure(0, weight=1)
            w.rowconfigure(1, weight=1)
            container = w
        self.frame = container
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        top = ttk.Frame(container, padding=(10, 10, 10, 4), style="Glide.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text=self.t("endgame.category"), style="Glide.TLabel").pack(side="left", padx=(0, 6))
        self.category_var = tk.StringVar(w, value="all")
        self.category_box = ttk.Combobox(
            top, state="readonly", width=22, textvariable=self.category_var,
            values=("all", *(cat.value for cat in EndgameCategory)), style="Glide.TCombobox",
        )
        self.category_box.pack(side="left")
        self.category_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())

        body = ttk.Frame(container, padding=10, style="Glide.TFrame")
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=2)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self.board = BoardCanvas(
            body, lambda _move: None, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
            artwork=app.board._artwork, translator=self.t, theme=app.theme,
        )
        self.board.configure(width=350, height=350)
        self.board.set_orientation(app.orientation)
        self.board.grid(row=0, column=0, sticky="nw", padx=(0, 8))

        right = ttk.Frame(body, style="Glide.TFrame")
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            right, columns=("title", "cat", "goal", "evidence"),
            show="headings", selectmode="browse", height=10,
        )
        for col, title, width in (
            ("title", "Title", 180),
            ("cat", "Material", 95),
            ("goal", "Goal", 100),
            ("evidence", "Evidence", 120),
        ):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

        self.detail = ttk.Label(right, style="Glide.TLabel", wraplength=400)
        self.detail.grid(row=1, column=0, sticky="w", pady=4)

        actions = ttk.Frame(right, style="Glide.TFrame")
        actions.grid(row=2, column=0, sticky="w")
        for key, handler in (
            ("endgame.play", self._play_selected),
            ("endgame.analyze", self._analyze_selected),
            ("endgame.editor", self._open_in_editor),
            ("endgame.study", self._add_to_study),
            ("endgame.train", self._create_exercise),
        ):
            button = ttk.Button(actions, text=self.t(key), command=handler)
            button.pack(side="left", padx=2)
            if key == "endgame.train":
                self.train_button = button

        self.status = ttk.Label(container, padding=(10, 0, 10, 10), style="Glide.TLabel", wraplength=720)
        self.status.grid(row=2, column=0, sticky="w")

        self._selecting = False
        self._refresh()
        if not embedded:
            modal_session.remember_focus(w, app.root)

    def _snapshot_from_fen(self, fen: str) -> LocalEndgamePosition:
        state = parse_fen(fen)
        assessment = assess_endgame_position(state)
        return LocalEndgamePosition(
            endgame_id="editor-snapshot",
            title=self.t("editor.title"),
            fen=to_fen(state),
            goal=(
                EndgameGoal.MATE_IN_ONE
                if assessment.evidence is EndgameEvidence.BOUNDED_RULE_PROOF
                else EndgameGoal.CONVERSION
            ),
            evidence=assessment.evidence,
            themes=("endgame",),
            origin="position-editor",
            note=self.t("endgame.title"),
        )

    def inspect_position(self, fen: str) -> None:
        position = self._snapshot_from_fen(fen)
        self._extra_items = (position,)
        self._refresh()
        self._select_fixture(position.endgame_id)

    def _refresh(self) -> None:
        cat_raw = self.category_var.get()
        cat_filter = None if cat_raw == "all" else EndgameCategory(cat_raw)
        collection = build_endgame_collection(self._extra_items, category_filter=cat_filter)
        self._items = collection.items
        for item in self.tree.get_children():
            self.tree.delete(item)
        for view in self._items:
            self.tree.insert(
                "", "end", iid=view.endgame_id,
                values=(view.title, view.category.value, view.goal.value, view.evidence.value),
            )
        if self._items:
            self._select_fixture(self._items[0].endgame_id)
        else:
            self._selected = None
            self.train_button.state(("disabled",))
            self.board.set_position(None, (), None, False)
            self.detail.configure(text="")

    def _find_fixture(self, endgame_id: str) -> LocalEndgamePosition | None:
        for item in (*self._extra_items, *LOCAL_ENDGAME_FIXTURES):
            if item.endgame_id == endgame_id:
                return item
        return None

    def _on_select(self) -> None:
        if self._selecting:
            return
        sel = self.tree.selection()
        if not sel:
            return
        self._select_fixture(sel[0])

    def _select_fixture(self, endgame_id: str) -> None:
        fixture = self._find_fixture(endgame_id)
        if fixture is None:
            return
        self._selected = fixture
        trainable = any(item.endgame_id == endgame_id and item.trainable for item in self._items)
        self.train_button.state(("!disabled",) if trainable else ("disabled",))
        state = parse_fen(fixture.fen)
        game = ChessGame(state, adjudicate_forced_capture_draws=False)
        self.board.set_position(game.state, (), None, game.rules.is_in_check(game.state))
        assessment = assess_endgame_position(state)
        self.detail.configure(
            text=f"{fixture.origin} · {assessment.category.value} · {assessment.evidence.value} — {fixture.note}"
        )

    def _play_selected(self) -> None:
        if self._selected is None:
            return
        fen = self._selected.fen
        if not self.embedded:
            self.window.destroy()
        self.app._start_editor_game(fen)

    def _analyze_selected(self) -> None:
        if self._selected is None:
            return
        game = ChessGame(parse_fen(self._selected.fen), adjudicate_forced_capture_draws=False)
        self.app._analyse_game(game, AnalysisMode.POSITION)

    def _open_in_editor(self) -> None:
        if self._selected is None:
            return
        game = ChessGame(parse_fen(self._selected.fen), adjudicate_forced_capture_draws=False)
        source = f"endgame:{self._selected.endgame_id}"
        if not self.embedded:
            self.window.destroy()
        self.app._open_position_editor(game, source=source)

    def _add_to_study(self) -> None:
        if self._selected is None:
            return
        path = PositionPath(self._selected.fen, ())
        self.window.destroy()
        self.app._open_studies(StudyGame.from_path(path), origin="authored")

    def _create_exercise(self) -> None:
        if self._selected is None or self.db is None:
            return
        result = self.app.command_bus.dispatch(CommandId.ENDGAME_TRAIN, CommandContext(),
                                               {"fixture": self._selected})
        if result.status is CommandStatus.OK:
            self.status.configure(text=self.t("learning.saved"))
        elif result.status is CommandStatus.BLOCKED:
            self.status.configure(text=self.t("learning.no_proof"))
        elif result.error is not None:
            self.status.configure(text=self.t("learning.error", error=result.error.detail))
