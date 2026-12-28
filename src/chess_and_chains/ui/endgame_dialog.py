"""Endgame Lab dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont, ttk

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
from .glide_views import WORKSPACE_MARGIN, workspace_card
from .pieces import OwnerSvgPieces
from .studio_actions import StudioActionRows, fit_studio_label
from .tk_compat import combobox_index, relabel_combobox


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
            container = ttk.Frame(parent, padding=(WORKSPACE_MARGIN, 0, WORKSPACE_MARGIN, WORKSPACE_MARGIN), style="Glide.Window.TFrame")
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
        self.controls = workspace_card(container, app, "endgame-controls", compact=True)
        self.controls.grid(row=0, column=0, sticky="ew", pady=(0, WORKSPACE_MARGIN))
        tools = self.controls.body
        tools.columnconfigure(0, weight=1)
        self.title = ttk.Label(tools, text=self.t("endgame.title"), style="Workspace.Title.TLabel")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        top = ttk.Frame(tools, style="Glide.Paper.TFrame")
        top.grid(row=1, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self.category_label = ttk.Label(top, text=self.t("endgame.category"), style="Glide.Paper.TLabel")
        self.category_label.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._category_ids = ("all", *(category.value for category in EndgameCategory))
        self.category_var = tk.StringVar(w, value=self.t("endgame.category_all"))
        self.category_box = ttk.Combobox(
            top, state="readonly", width=10, textvariable=self.category_var,
            values=self._category_labels(), style="Glide.TCombobox",
        )
        self.category_box.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.category_box.current(0)
        self.category_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        self.theme_label = ttk.Label(top, text=self.t("endgame.theme_filter"), style="Glide.Paper.TLabel")
        self.theme_label.grid(row=0, column=2, sticky="ew", padx=(0, 6))
        self._theme_ids = ("all",)
        self.theme_var = tk.StringVar(w, value=self.t("endgame.theme_all"))
        self.theme_box = ttk.Combobox(
            top, state="readonly", width=10, textvariable=self.theme_var,
            values=(self.t("endgame.theme_all"),), style="Glide.TCombobox",
        )
        self.theme_box.grid(row=0, column=3, sticky="ew", padx=(0, 6))
        self.theme_box.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        top.columnconfigure(3, weight=1)
        self._update_theme_options()

        pair = ttk.Frame(container, style="Glide.Window.TFrame")
        pair.grid(row=1, column=0, sticky="ew")
        pair.columnconfigure((0, 1), weight=1, uniform="panes")
        self.board_card = workspace_card(pair, app, "endgame-board", compact=True)
        self.catalog = workspace_card(pair, app, "endgame-catalog", compact=True)
        self.surfaces = (self.controls, self.board_card, self.catalog)
        self.board_card.grid(row=0, column=0, sticky="new", padx=(0, WORKSPACE_MARGIN // 2))
        self.catalog.grid(row=0, column=1, sticky="new", padx=(WORKSPACE_MARGIN // 2, 0))

        previous = None

        def layout(_event):
            nonlocal previous
            width = pair.winfo_width()
            if width <= 1:
                return
            # Measure unwrapped labels independently of the current allocation.
            # Leave space for a second action before showing two adjacent panes.
            sizes = []
            for button in actions.buttons:
                inset = 2 * int(button.cget("padx")) + 8
                text = int(button.tk.call("font", "measure", button.cget("font"), button.cget("text")))
                sizes.append(text + inset)
                available = max(1, width - 2 * self.catalog.pad_x - inset)
                wrap = available if text > available else 0
                if button.cget("wraplength") != wrap:
                    button.configure(wraplength=wrap)
            row = max(sizes) + min(sizes) + self.catalog.context.tokens.gap_compact
            required = 2 * (row + 2 * self.catalog.pad_x) + WORKSPACE_MARGIN
            stacked = width < max(self.catalog.context.tokens.two_column_min_width, required)
            if previous == stacked:
                return
            previous = stacked
            self.board_card.grid_configure(columnspan=2 if stacked else 1,
                                           padx=0 if stacked else (0, WORKSPACE_MARGIN // 2))
            self.catalog.grid_configure(row=int(stacked), column=0 if stacked else 1,
                                        columnspan=2 if stacked else 1,
                                        pady=(WORKSPACE_MARGIN if stacked else 0, 0),
                                        padx=0 if stacked else (WORKSPACE_MARGIN // 2, 0))

        self.board = BoardCanvas(
            self.board_card.body, lambda _move: None, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
            artwork=app.board._artwork, translator=self.t, theme=app.theme,
        )
        self.board.configure(width=1, height=280)
        self.board.set_orientation(app.orientation)
        self.board.pack(fill="x")
        self.board.bind("<Configure>", self._size_board, add="+")
        right = self.catalog.body
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            right, columns=("title", "cat", "goal", "evidence"),
            show="headings", selectmode="browse", height=10,
        )
        self._columns = (
            ("title", "endgame.column_title", 180),
            ("cat", "endgame.column_material", 95),
            ("goal", "endgame.column_goal", 100),
            ("evidence", "endgame.column_evidence", 120),
        )
        self.fit_columns()
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll = ttk.Scrollbar(right, orient="horizontal", command=self.tree.xview)
        tree_scroll.grid(row=1, column=0, sticky="ew")
        vertical = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        self.tree.configure(xscrollcommand=tree_scroll.set, yscrollcommand=vertical.set)
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

        self.detail = ttk.Label(right, style="Glide.Paper.TLabel", wraplength=400)
        self.detail.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)
        fit_studio_label(self.detail, right)

        self.actions = actions = StudioActionRows(right, self.t, (
            ("endgame.play", self._play_selected),
            ("endgame.analyze", self._analyze_selected),
            ("endgame.editor", self._open_in_editor),
            ("endgame.study", self._add_to_study),
            ("endgame.train", self._create_exercise),
        ))
        actions.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.train_button = actions.buttons[-1]
        pair.bind("<Configure>", layout, add="+")
        for button in actions.buttons:
            button.bind("<Configure>", layout, add="+")
        actions.bind("<<ThemeChanged>>", layout, add="+")

        self.status = ttk.Label(right, style="Glide.Paper.TLabel", wraplength=240)
        self.status.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        fit_studio_label(self.status, right)

        self._selecting = False
        self._refresh()
        if not embedded:
            modal_session.remember_focus(w, app.root)

    def _size_board(self, event) -> None:
        height = max(220, min(520, event.width))
        if int(self.board["height"]) != height:
            self.board.configure(height=height)

    def fit_columns(self) -> None:
        style = ttk.Style(self.tree)
        heading_font = tkfont.Font(root=self.tree, font=style.lookup("Treeview.Heading", "font") or "TkHeadingFont")
        for column, key, minimum in self._columns:
            text = self.t(key)
            width = max(minimum, heading_font.measure(text) + 2 * WORKSPACE_MARGIN + 12)
            self.tree.heading(column, text=text, anchor="w")
            self.tree.column(column, width=width, minwidth=width, anchor="w", stretch=False)

    def relabel(self) -> None:
        self.t = self.app.t
        self.board.t = self.t
        self.category_label.configure(text=self.t("endgame.category"))
        self.theme_label.configure(text=self.t("endgame.theme_filter"))
        relabel_combobox(self.category_box, self._category_labels())
        self._update_theme_options()
        self.actions.relabel(self.t)
        self.fit_columns()
        for item in self._items:
            self.tree.item(item.endgame_id, values=self._row_labels(item))
        if self._selected is not None:
            self._render_detail(self._selected, ChessGame(
                parse_fen(self._selected.fen), adjudicate_forced_capture_draws=False,
            ))
        elif not self._items:
            self.status.configure(text=self.t("endgame.empty"))

    def _category_labels(self) -> tuple[str, ...]:
        return (self.t("endgame.category_all"),
                *(self.t(f"endgame.category.{category.value}") for category in EndgameCategory))

    def _row_labels(self, item) -> tuple[str, ...]:
        return (
            self._fixture_title(item),
            self.t(f"endgame.category.{item.category.value}"),
            self.t(f"endgame.goal.{item.goal.value}"),
            self.t(f"endgame.evidence.{item.evidence.value}"),
        )

    def _fixture_title(self, item) -> str:
        if item.endgame_id == "editor-snapshot":
            return self.t("editor.title")
        return self._translated(f"endgame.fixture.{item.endgame_id}.title", item.title)

    def _update_theme_options(self) -> None:
        selected = combobox_index(self.theme_box)
        selected_theme = self._theme_ids[selected] if 0 <= selected < len(self._theme_ids) else "all"
        themes = tuple(sorted({
            theme for item in (*LOCAL_ENDGAME_FIXTURES, *self._extra_items)
            for theme in item.themes
        }))
        self._theme_ids = ("all", *themes)
        labels = (self.t("endgame.theme_all"), *(
            self._translated(f"endgame.theme.{theme}", theme) for theme in themes
        ))
        self.theme_box.configure(values=labels)
        self.theme_box.current(self._theme_ids.index(selected_theme) if selected_theme in self._theme_ids else 0)

    def _translated(self, key: str, fallback: str) -> str:
        try:
            value = self.t(key)
        except KeyError:
            return fallback
        return fallback if value == key else value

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
        self._update_theme_options()
        self._refresh()
        self._select_fixture(position.endgame_id)

    def _refresh(self) -> None:
        category_index = combobox_index(self.category_box)
        category_id = self._category_ids[category_index] if 0 <= category_index < len(self._category_ids) else "all"
        theme_index = combobox_index(self.theme_box)
        theme_id = self._theme_ids[theme_index] if 0 <= theme_index < len(self._theme_ids) else "all"
        cat_filter = None if category_id == "all" else EndgameCategory(category_id)
        theme_filter = None if theme_id == "all" else theme_id
        collection = build_endgame_collection(
            self._extra_items, category_filter=cat_filter, theme_filter=theme_filter,
        )
        self._items = collection.items
        for item in self.tree.get_children():
            self.tree.delete(item)
        for view in self._items:
            self.tree.insert(
                "", "end", iid=view.endgame_id,
                values=self._row_labels(view),
            )
        if self._items:
            self.status.configure(text="")
            self._select_fixture(self._items[0].endgame_id)
        else:
            self._selected = None
            self.train_button.state(("disabled",))
            self.board.set_position(None, (), None, False)
            self.detail.configure(text="")
            self.status.configure(text=self.t("endgame.empty"))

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
        self._render_detail(fixture, game)

    def _render_detail(self, fixture: LocalEndgamePosition, game: ChessGame) -> None:
        state = game.state
        assessment = assess_endgame_position(state)
        view = next((item for item in self._items if item.endgame_id == fixture.endgame_id), None)
        evidence = view.evidence if view is not None else assessment.evidence
        title = self._fixture_title(fixture)
        note = (self.t("endgame.title") if fixture.endgame_id == "editor-snapshot"
                else self._translated(f"endgame.fixture.{fixture.endgame_id}.note", fixture.note))
        origin = self.t("endgame.origin.local") if fixture.origin == "authored/local" else fixture.origin
        lines = [
            title,
            f"{self.t('endgame.origin')}: {origin}",
            f"{self.t('endgame.category')}: {self.t(f'endgame.category.{assessment.category.value}')}",
            f"{self.t('endgame.evidence_label')}: {self.t(f'endgame.evidence.{evidence.value}')}",
        ]
        if evidence is EndgameEvidence.RULES_STATE:
            from .position_editor import position_outcome_label

            outcome = game.outcome()
            lines.append(self.t(
                "endgame.rule_result",
                result=position_outcome_label(self.t, outcome.status, outcome.winner or state.turn),
            ))
        elif evidence is EndgameEvidence.BOUNDED_RULE_PROOF:
            lines.append(self.t(
                "endgame.proof_summary",
                mate_in=assessment.mate_in or 1,
                positions=assessment.positions_checked,
            ))
        lines.extend((
            note,
            self.t("endgame.engine_note"),
            self.t("endgame.theory_note"),
            self.t("endgame.evidence_note"),
        ))
        self.detail.configure(text="\n".join(line for line in lines if line))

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
        if not self.embedded:
            self.window.destroy()
        self.app._open_studies(StudyGame.from_path(path), origin="authored")

    def _create_exercise(self) -> None:
        if self._selected is None or self.db is None:
            return
        result = self.app.command_bus.dispatch(CommandId.ENDGAME_TRAIN, CommandContext(),
                                               {"fixture": self._selected})
        if result.status is CommandStatus.OK:
            self.app.open_training()
            if self.app._start_personal_exercise_training(str(result.data)):
                self.status.configure(text=self.t("endgame.training_started"))
            else:
                self.status.configure(text=self.t("endgame.training_saved_not_started"))
        elif result.status is CommandStatus.BLOCKED:
            self.status.configure(text=self.t("learning.no_proof"))
        elif result.error is not None:
            self.status.configure(text=self.t("learning.error", error=result.error.detail))
