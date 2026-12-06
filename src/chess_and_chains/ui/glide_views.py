# SPDX-License-Identifier: MPL-2.0
"""Glide views for the Chess & Chains home and software catalog."""
from __future__ import annotations

from dataclasses import replace
import sqlite3
from threading import Event
import tkinter as tk
from tkinter import ttk
from webbrowser import open_new_tab
from datetime import datetime

from glide_bento.card import BentoCard
from glide_bento.charts import LineChart, ProgressBar
from glide_bento.data import Point, Series, series
from glide_bento.components import BentoMetric
from glide_bento.context import BentoContext
from glide_bento.grid import BentoGrid
from glide_bento.marketing import PortfolioView
from glide_bento.showcase import bento_entries
from glide_bento.specs import BentoCardSpec
from glide_shell import background, modal_session, software_catalog, window_lifetime
from glide_shell.color_roles import ThemeProvider
from glide_shell.controls import ShellButton
from glide_shell.showcase import ShowcaseEnv, ShowcaseRegistry, shell_entries

from ..application.viewmodels import build_dashboard_view
from ..application.daily_puzzle import DailyPuzzleState, daily_puzzle, local_day
from ..application.learning_analytics import learning_statistics, review_summary, weakness_profile
from ..application.analysis import build_analysis_studio_view
from ..chess import ChessError, ChessGame, Color, Move, to_fen, to_san
from ..engines.bot import EngineConfigError
from ..engines.analysis import AnalysisProgress, AnalysisResult, JobStatus, critical_moments
from ..puzzles.training import ChainKind
from ..puzzles.catalog import IndexedPuzzlePack
from ..storage import StorageError
from .board import screen_cell
from .board import BoardCanvas
from .theme import font_spec
from .tk_compat import combobox_index, combobox_selection


def shell_roles(palette):
    mode = "dark" if palette.is_dark else "light"
    return ThemeProvider(mode, accent=palette.brand_blue, overrides={mode: {
        "bg": palette.window, "card": palette.paper, "input": palette.paper,
        "input_border": palette.line, "text": palette.ink, "muted": palette.muted_ink,
        "line": palette.line,
    }}).roles()


def bento_context(app, owner):
    scale = app.settings.font_scale_choice
    weight = app.settings.font_weight_choice

    def font(size, emphasis, slant="roman"):
        return font_spec(size, emphasis, slant, scale_choice=scale, weight_choice=weight)

    def button(master, text, command, role):
        variant = "primary" if role in {"accent", "primary"} else "secondary"
        return ShellButton(master, text, command, roles, variant=variant, font=font(10, "normal"))

    roles = shell_roles(app.theme)
    return BentoContext(theme=roles, font_provider=font, button_factory=button,
                        after_scope=window_lifetime.scope_for(owner))


class BoardPreview(tk.Canvas):
    """Non-interactive projection of the current GameController position."""

    def __init__(self, master, app, *, size=220, orientation=None):
        super().__init__(master, width=size, height=size, highlightthickness=0, takefocus=0)
        self.app = app
        self.orientation = orientation
        self.position = None
        self.position_label = ""
        self._signature = None
        self._pending = None
        self.scope = window_lifetime.scope_for(self)
        self.bind("<Configure>", self._schedule_draw, add="+")

    def set_position(self, position, label, *, orientation=None):
        self.position = position
        self.position_label = label
        if orientation is not None:
            self.orientation = orientation
        self._schedule_draw()

    def set_theme(self, palette):
        self.configure(background=palette.acetate)
        self._schedule_draw()

    def _schedule_draw(self, _event=None):
        if self._pending is None and not self.scope.closed:
            self._pending = self.scope.after_idle(self._draw_position)

    def _draw_position(self):
        self._pending = None
        if self.position is None:
            return
        width = max(1, self.winfo_width())
        height = max(1, self.winfo_height())
        size = min(width, height)
        signature = (
            self.position.board, self.orientation or self.app.orientation, size,
            self.app.theme.square_light, self.app.theme.square_dark,
            self.app.theme.line,
            self.app.board.piece_set, id(self.app.board.renderer),
        )
        if signature == self._signature:
            return
        self._signature = signature
        self.delete("all")
        inset = max(2, round(size * 0.035))
        cell = max(1, (size - inset * 2) // 8)
        board_size = cell * 8
        x_offset = (width - board_size) // 2
        y_offset = (height - board_size) // 2
        light = self.app.theme.square_light
        dark = self.app.theme.square_dark
        orientation = self.orientation or self.app.orientation
        renderer = self.app.board.renderer
        for square, piece in enumerate(self.position.board):
            column, row = screen_cell(square, orientation)
            x0 = x_offset + column * cell
            y0 = y_offset + row * cell
            square_color = light if (column + row) % 2 == 0 else dark
            self.create_rectangle(x0, y0, x0 + cell, y0 + cell, fill=square_color, outline=square_color)
            if piece is not None:
                renderer.draw(self, x0 + cell / 2, y0 + cell / 2, cell * 0.9, piece)
        border = self.app.theme.line
        self.create_rectangle(
            x_offset - 1, y_offset - 1,
            x_offset + board_size + 1, y_offset + board_size + 1,
            fill="", outline=border, width=max(1, round(size * 0.006)),
        )


class ScrollPane(tk.Frame):
    """Fit the content to the viewport width and expose vertical keyboard scrolling."""

    def __init__(self, master, background):
        super().__init__(master, bg=background)
        self.canvas = tk.Canvas(self, bg=background, borderwidth=0, highlightthickness=0, takefocus=1)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.content = tk.Frame(self.canvas, bg=background)
        item = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(item, width=event.width))
        self.content.bind("<Configure>", lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox(item)))
        for key, direction in (("Prior", -1), ("Next", 1)):
            self.canvas.bind(f"<{key}>", lambda _event, delta=direction: self.canvas.yview_scroll(delta, "pages"))
        self.canvas.bind("<MouseWheel>", self._mousewheel)
        self.canvas.bind("<Button-4>", lambda _event: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda _event: self.canvas.yview_scroll(1, "units"))

    def track_actions(self, widget):
        widget.bind("<FocusIn>", self._reveal_focus, add="+")
        widget.bind("<MouseWheel>", self._mousewheel, add="+")
        widget.bind("<Button-4>", lambda _event: self.canvas.yview_scroll(-1, "units"), add="+")
        widget.bind("<Button-5>", lambda _event: self.canvas.yview_scroll(1, "units"), add="+")
        for child in widget.winfo_children():
            self.track_actions(child)

    def _mousewheel(self, event):
        if event.delta:
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def _reveal_focus(self, event):
        widget = event.widget
        region = self.canvas.bbox("all")
        if not region or widget is self.canvas:
            return
        y = widget.winfo_rooty() - self.canvas.winfo_rooty()
        delta = min(y, 0) or max(0, y + widget.winfo_height() - self.canvas.winfo_height())
        if delta:
            self.canvas.yview_moveto((self.canvas.canvasy(0) + delta) / max(1, region[3]))


class ChessHome(ScrollPane):
    def __init__(self, master, app):
        super().__init__(master, app.theme.window)
        self.app = app
        self.dashboard = None
        self._build()

    def set_theme(self, roles):
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        context = bento_context(self.app, self)
        self.dashboard.update_theme(context)
        self._apply_theme(context, roles)
        self._update_text()
        self.refresh()

    def _build(self):
        app = self.app
        context = bento_context(app, self)
        self._theme_context = context
        self._themed_labels = []
        self._themed_frames = []
        self._themed_buttons = []
        self._cards = {}
        self._card_title_keys = {}
        self._locale = app.t.locale

        self.header = tk.Frame(self.content, bg=app.theme.window)
        self.header.pack(fill="x", padx=20, pady=(20, 14))
        self._themed_frames.append((self.header, "canvas_bg"))
        self.eyebrow = self._label(
            self.header, "home.eyebrow", "text_muted", 9, "bold", "canvas_bg",
        )
        self.eyebrow.pack(anchor="w")
        self.headline = self._label(
            self.header, "home.headline", "text_primary", 28, "bold", "canvas_bg",
        )
        self.headline.pack(anchor="w", pady=(3, 0))
        self.intro = self._label(
            self.header, "home.intro", "text_muted", 11, "normal", "canvas_bg",
        )
        self.intro.pack(anchor="w", pady=(3, 0))
        self.trust = tk.Label(
            self.header, text="", justify="left", anchor="w",
            bg=context.resolve_color("canvas_bg"), fg=context.resolve_color("text_muted"),
            font=("TkFixedFont", 9),
        )
        self.trust.pack(anchor="w", pady=(8, 0))

        self.dashboard = BentoGrid(self.content, context)
        self.dashboard.pack(fill="x")
        self.training_progress = None
        self.training_empty = None
        self.progress_empty = None
        self.metrics = []

        # Reading order: continue -> new today -> keep going -> find again -> discover.
        cards = (
            ("play", "home.hero.title", "featured", 2, 4),
            ("daily_puzzle", "home.daily.title", "featured", 1, 4),
            ("training", "home.training.title", "standard", 1, 3),
            ("progress", "home.progress.title", "standard", 1, 3),
            ("device", "home.device.title", "standard", 1, 3),
            ("analysis", "home.analysis", "standard", 1, 2),
            ("library", "home.library", "standard", 1, 2),
            ("openings", "opening.menu", "compact", 1, 1),
            ("ecosystem", "home.software", "compact", 1, 1),
        )
        for order, (key, title_key, variant, span, weight) in enumerate(cards):
            spec = BentoCardSpec(
                key, title=app.t(title_key), variant=variant, span=span, order=order, weight=weight,
            )
            card = BentoCard(self.dashboard, context, spec=spec)
            self._cards[key] = card
            self._card_title_keys[key] = title_key
            self._themed_frames.append((card.body, "card_bg"))
            self.dashboard.add_card(card)

        self._build_play_card(context)
        self._build_daily_card(context)
        self._build_device_card(context)
        self._build_training_card(context)
        self._build_analysis_card(context)
        self._build_library_card(context)
        self._build_openings_card(context)
        self._build_progress_card(context)
        self._build_ecosystem_card(context)
        for card in self._cards.values():
            self.track_actions(card)
        self._update_text()
        self.refresh()

    def _label(self, master, key, color_role, size, emphasis="normal", bg_role="card_bg"):
        label = tk.Label(
            master, text=self.app.t(key), justify="left", anchor="w", wraplength=560,
            bg=self._theme_context.resolve_color(bg_role),
            fg=self._theme_context.resolve_color(color_role),
            font=self._theme_context.resolve_font(size, emphasis),
        )
        self._themed_labels.append((label, key, color_role, size, emphasis, bg_role))
        if bg_role == "card_bg":
            label.bind("<Configure>", self._fit_wrap, add="+")
        return label

    @staticmethod
    def _fit_wrap(event):
        """Wrap card copy at the width the Bento column actually grants (B11)."""
        width = max(80, event.width)
        if abs(int(event.widget.cget("wraplength")) - width) > 2:
            event.widget.configure(wraplength=width)

    def _button(self, parent, key, callback, role="neutral"):
        button = self._theme_context.make_button(parent, self.app.t(key), callback, role)
        self._themed_buttons.append((button, key))
        return button

    def _build_play_card(self, context):
        app = self.app
        card = self._cards["play"]
        row = tk.Frame(card.body, bg=context.resolve_color("card_bg"))
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        self._themed_frames.append((row, "card_bg"))
        copy = tk.Frame(row, bg=context.resolve_color("card_bg"))
        copy.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._themed_frames.append((copy, "card_bg"))
        self.hero_description = self._label(
            copy, "home.hero.description", "text_muted", 11, bg_role="card_bg",
        )
        self.hero_description.pack(fill="x", pady=(0, 8))
        self.hero_status = self._label(
            copy, "home.hero.starting_position", "text_muted", 9, "bold", "card_bg",
        )
        self.hero_status.pack(fill="x", pady=(0, 10))
        self.action_row = tk.Frame(copy, bg=context.resolve_color("card_bg"))
        self.action_row.pack(fill="x", pady=(0, 8))
        self._themed_frames.append((self.action_row, "card_bg"))
        self.primary_action = self._button(self.action_row, "home.hero.start_bot", app.open_home_bot_game, "accent")
        self.primary_action.pack(side="left", padx=(0, 8))
        self.local_action = self._button(self.action_row, "home.hero.local_game", app.open_home_local_game)
        self.local_action.pack(side="left")
        self.secondary_row = tk.Frame(copy, bg=context.resolve_color("card_bg"))
        self.secondary_row.pack(fill="x")
        self._themed_frames.append((self.secondary_row, "card_bg"))
        self.open_board = self._button(self.secondary_row, "home.open_board", app.open_home_game)
        self.open_board.pack(side="left", padx=(0, 8))
        self.level_action = self._button(self.secondary_row, "home.hero.bot_level", self._open_bot_level)
        self.level_action.pack(side="left")

        self.preview = BoardPreview(row, app)
        self.preview.grid(row=0, column=1, sticky="e")
        row.bind("<Configure>", self._layout_hero, add="+")

    def _build_daily_card(self, context):
        body = self._cards["daily_puzzle"].body
        row = tk.Frame(body, bg=context.resolve_color("card_bg"))
        row.pack(fill="x")
        self._themed_frames.append((row, "card_bg"))
        self.daily_preview = BoardPreview(row, self.app, size=120, orientation="white")
        self.daily_preview.pack(side="left", anchor="n", padx=(0, 12))
        facts = tk.Frame(row, bg=context.resolve_color("card_bg"))
        facts.pack(side="left", fill="both", expand=True)
        self._themed_frames.append((facts, "card_bg"))
        self.daily_task = self._label(facts, "home.daily.loading", "text_primary", 11, "bold")
        self.daily_task.pack(fill="x")
        self.daily_themes = self._label(facts, "home.daily.loading", "text_muted", 9)
        self.daily_themes.pack(fill="x", pady=(4, 0))
        self.daily_state = self._label(facts, "home.daily.loading", "text_muted", 9)
        self.daily_state.pack(fill="x", pady=(4, 0))
        self.daily_action = self._theme_context.make_button(
            body, self.app.t("home.daily.solve"), self._daily_action, "accent",
        )
        self.daily_action.pack(anchor="w", pady=(10, 6))
        self.daily_footer = self._label(body, "home.daily.loading", "text_muted", 9)
        self.daily_footer.pack(fill="x")
        self.daily = None
        self._daily_available = False

    def _daily_action(self):
        if self._daily_available and self.daily is not None:
            self.app.open_daily_puzzle(self.daily.puzzle.puzzle_id)
        else:
            self.app._open_resources_dialog()

    def _build_device_card(self, context):
        body = self._cards["device"].body
        self.device_rows = {}
        for key in ("engine", "catalogue", "network"):
            row = tk.Frame(body, bg=context.resolve_color("card_bg"))
            row.pack(fill="x", pady=(0, 8))
            self._themed_frames.append((row, "card_bg"))
            dot = tk.Canvas(row, width=10, height=10, highlightthickness=0, takefocus=0,
                            bg=context.resolve_color("card_bg"))
            dot.pack(side="left", anchor="n", pady=(4, 0), padx=(0, 10))
            text = tk.Frame(row, bg=context.resolve_color("card_bg"))
            text.pack(side="left", fill="x", expand=True)
            self._themed_frames.append((text, "card_bg"))
            title = self._label(text, f"home.device.{key}", "text_primary", 10, "bold")
            title.pack(fill="x")
            detail = tk.Label(text, text="", justify="left", anchor="w",
                              bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
                              font=context.resolve_font(9, "normal"))
            detail.pack(fill="x")
            status = tk.Label(row, text="", anchor="e",
                              bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_primary"),
                              font=("TkFixedFont", 9))
            status.pack(side="right", anchor="n")
            self.device_rows[key] = (dot, detail, status, "idle")
        self._button(body, "home.device.open", self.app._open_resources_dialog).pack(anchor="w", pady=(2, 0))

    def _set_device_row(self, key, state, detail, status):
        dot, detail_label, status_label, _old = self.device_rows[key]
        self.device_rows[key] = (dot, detail_label, status_label, state)
        detail_label.configure(text=detail)
        status_label.configure(text=status)
        self._paint_dot(dot, state)

    def _paint_dot(self, dot, state):
        theme = self.app.theme
        dot.delete("all")
        if state == "idle":
            dot.create_oval(1, 1, 9, 9, outline=theme.muted_ink, width=2)
        else:
            fill = {"ok": theme.confirm, "error": theme.delete}.get(state, theme.muted_ink)
            dot.create_oval(1, 1, 9, 9, fill=fill, outline="")

    def _engine_status(self):
        try:
            config = self.app._configured_engine(self.app.settings)
        except (EngineConfigError, KeyError, OSError, ValueError):
            return False, None
        if config.is_mock:
            return False, None
        return True, config.display_name

    def _format_count(self, count):
        separator = "\u202f" if self.app.t.locale == "de" else ","
        return f"{count:,}".replace(",", separator)

    def _refresh_status(self, engine_ready, engine_name):
        app = self.app
        pack = getattr(app, "pack", None)
        loading = bool(getattr(app, "_pack_loading", False))
        count = len(pack.puzzles) if pack is not None else 0
        catalogue_ready = not loading and count > 0
        chips = [app.t("home.trust.offline"), app.t("home.trust.account"), app.t("home.trust.telemetry")]
        if engine_ready:
            chips.append(app.t("home.trust.engine", engine=engine_name))
        self.trust.configure(text="  ·  ".join(chips))
        self._set_device_row(
            "engine", "ok" if engine_ready else "error",
            engine_name or app.t("home.device.engine_bundled"),
            app.t("home.device.ready" if engine_ready else "home.device.missing"),
        )
        self._set_device_row(
            "catalogue", "idle" if loading else "ok" if catalogue_ready else "error",
            app.t("home.device.catalogue_count", count=self._format_count(count)) if count else
            app.t("home.device.catalogue_none"),
            app.t("home.device.checking" if loading else "home.device.ready" if catalogue_ready else "home.device.missing"),
        )
        self._set_device_row("network", "idle", app.t("home.device.network_detail"), app.t("home.device.not_needed"))
        self._refresh_daily(pack, loading, count)

    def _refresh_daily(self, pack, loading, count):
        app = self.app
        self.daily = None
        if loading or pack is None or count == 0:
            self._daily_available = False
            self.daily_preview.pack_forget()
            self.daily_task.configure(text=app.t("home.daily.loading" if loading else "home.daily.unavailable"))
            self.daily_themes.configure(text="")
            self.daily_state.configure(text="" if loading else app.t("home.daily.unavailable_hint"))
            self.daily_footer.configure(text="")
            self.daily_action.set_text(app.t("home.device.open"))
            if loading:
                self.daily_action.pack_forget()
            elif not self.daily_action.winfo_manager():
                self.daily_action.pack(anchor="w", pady=(10, 6), before=self.daily_footer)
            return
        solved, review = set(), set()
        if app.db is not None:
            try:
                solved, review = app.db.puzzle_training_ids(pack.manifest.pack_id)
            except (sqlite3.Error, StorageError):
                pass
        today = local_day(datetime.now().astimezone())
        self.daily = daily = daily_puzzle(
            pack.puzzles, pack.manifest.pack_id, today, solved_ids=solved, review_ids=review,
        )
        self._daily_available = True
        side = app.t("home.daily.white" if daily.player_color is Color.WHITE else "home.daily.black")
        goal = (
            app.t("home.daily.mate_in", count=daily.mate_in) if daily.mate_in else
            app.t("home.daily.moves_one") if daily.player_moves == 1 else
            app.t("home.daily.moves", count=daily.player_moves)
        )
        self.daily_task.configure(text=app.t("home.daily.task", side=side, goal=goal))
        self.daily_themes.configure(
            text="  ·  ".join(app.t.puzzle_theme_label(theme) for theme in daily.display_themes),
        )
        state_key = {
            DailyPuzzleState.OPEN: "home.daily.state_open",
            DailyPuzzleState.SOLVED: "home.daily.state_solved",
            DailyPuzzleState.REVIEW: "home.daily.state_review",
        }[daily.state]
        self.daily_state.configure(text=app.t(state_key, day=today.strftime("%d.%m.") if app.t.locale == "de"
                                                else today.strftime("%b %d")))
        self.daily_action.set_text(app.t(
            "home.daily.again" if daily.state is DailyPuzzleState.SOLVED else "home.daily.solve",
        ))
        if not self.daily_action.winfo_manager():
            self.daily_action.pack(anchor="w", pady=(10, 6), before=self.daily_footer)
        footer_count = pack.manifest.count if isinstance(pack, IndexedPuzzlePack) else count
        self.daily_footer.configure(text=app.t("home.daily.footer", count=self._format_count(footer_count)))
        if not self.daily_preview.winfo_manager():
            self.daily_preview.pack(side="left", anchor="n", padx=(0, 12), before=self.daily_task.master)
        try:
            position = daily.puzzle.start_state()
        except (ChessError, ValueError):
            position = daily.puzzle.initial_state()
        orientation = "white" if daily.player_color is Color.WHITE else "black"
        self.daily_preview.set_position(position, self.daily_task.cget("text"), orientation=orientation)

    def _build_training_card(self, context):
        body = self._cards["training"].body
        self.training_description = self._label(
            body, "home.training.description", "text_muted", 10,
        )
        self.training_description.pack(fill="x", pady=(0, 8))
        self.training_progress = ProgressBar(body, value=None, context=context)
        self.training_progress.pack(fill="x", pady=(0, 8))
        self.training_empty = self._label(
            body, "home.training.start_hint", "text_muted", 9,
        )
        self.training_empty.pack(fill="x")
        self._button(body, "home.training.open", self.app.open_home_training, "accent").pack(
            anchor="w", pady=(8, 0),
        )

    def _build_analysis_card(self, context):
        body = self._cards["analysis"].body
        self.analysis_description = self._label(body, "home.analysis.description", "text_muted", 10)
        self.analysis_description.pack(fill="x", pady=(0, 8))
        action = self._button(
            body, "analysis.workspace.open", self.app.open_analysis, "accent",
        )
        action.pack(anchor="w")

    def _build_library_card(self, context):
        body = self._cards["library"].body
        self.library_description = self._label(body, "home.library.description", "text_muted", 10)
        self.library_description.pack(fill="x", pady=(0, 8))
        self._button(body, "button.library", self.app._open_library, "accent").pack(anchor="w", pady=(0, 6))
        self._button(body, "study.workspace.open_workspace", self.app.open_study_workspace).pack(anchor="w")

    def _build_openings_card(self, context):
        body = self._cards["openings"].body
        self._button(body, "home.open_openings", self.app._open_opening_lab, "neutral").pack(anchor="w")

    def _build_progress_card(self, context):
        body = self._cards["progress"].body
        self.progress_empty = self._label(body, "home.progress.empty", "text_muted", 10)
        self.progress_empty.pack(fill="x")
        metrics_row = tk.Frame(body, bg=context.resolve_color("card_bg"))
        metrics_row.pack(fill="x")
        metrics_row.columnconfigure((0, 1), weight=1, uniform="progress")
        self._themed_frames.append((metrics_row, "card_bg"))
        self.metrics_container = metrics_row
        for column, key in enumerate(("home.games_saved", "home.puzzles_solved")):
            metric = BentoMetric(metrics_row, context, value="0", label=self.app.t(key))
            metric.grid(row=0, column=column, sticky="ew", padx=(0, 8) if column == 0 else (8, 0))
            self.metrics.append(metric)
        metrics_row.pack_forget()

    def _build_ecosystem_card(self, context):
        body = self._cards["ecosystem"].body
        self.ecosystem_description = self._label(body, "home.ecosystem.description", "text_muted", 10)
        self.ecosystem_description.pack(fill="x", pady=(0, 8))
        self._button(body, "home.open_catalog", self.app.show_software, "neutral").pack(anchor="w")

    def _layout_hero(self, event):
        if not hasattr(self, "preview"):
            return
        narrow = event.width < 560
        if narrow:
            self.preview.grid_configure(row=1, column=0, sticky="ew", pady=(12, 0))
            preview_size = min(200, max(144, event.width - 44))
            self.preview.configure(width=preview_size, height=preview_size)
            self.preview.grid_columnconfigure(0, weight=1)
        else:
            self.preview.grid_configure(row=0, column=1, sticky="e", pady=0)
            preview_size = 240 if event.width >= 620 else 220
            self.preview.configure(width=preview_size, height=preview_size)
        description_width = event.width if narrow else event.width - preview_size - 12
        self.hero_description.configure(wraplength=max(1, description_width))
        if narrow:
            self.primary_action.pack_forget()
            self.local_action.pack_forget()
            self.primary_action.pack(side="top", fill="x", pady=(0, 6))
            self.local_action.pack(side="top", fill="x")
            self.open_board.pack(side="top", fill="x", pady=(0, 6))
            self.level_action.pack(side="top", fill="x")
        else:
            self.primary_action.pack_forget()
            self.local_action.pack_forget()
            self.primary_action.pack(side="left", padx=(0, 8))
            self.local_action.pack(side="left")
            self.open_board.pack_forget()
            self.level_action.pack_forget()
            self.open_board.pack(side="left", padx=(0, 8))
            self.level_action.pack(side="left")

    def _open_bot_level(self):
        self.app.open_home_game()
        self.app.level_menu.focus_set()

    def _update_text(self):
        app = self.app
        self._locale = app.t.locale
        for key, title_key in self._card_title_keys.items():
            card = self._cards[key]
            card.spec.title = app.t(title_key)
            header = card.set_header(card.spec.title, card.spec.icon, card.spec.subtitle, card.spec.heading_action)
            # Bento 0.5.2 re-packs a replaced header after the body; keep title -> content order.
            header.pack_configure(before=card.body)
        for label, key, _color, _size, _emphasis, _bg in self._themed_labels:
            if label is self.intro and getattr(self, "_hero_intro_key", None):
                label.configure(text=app.t(self._hero_intro_key))
                continue
            label.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            button.set_text(app.t(key))
        if self.metrics:
            for metric, key in zip(self.metrics, ("home.games_saved", "home.puzzles_solved"), strict=True):
                metric.label_str = app.t(key)
                metric._text_label.configure(text=metric.label_str)

    def _apply_theme(self, context, roles):
        card_bg = context.resolve_color("card_bg")
        for frame, role in self._themed_frames:
            frame.configure(bg=context.resolve_color(role))
        for label, _key, color_role, size, emphasis, bg_role in self._themed_labels:
            label.configure(
                bg=context.resolve_color(bg_role),
                fg=context.resolve_color(color_role),
                font=context.resolve_font(size, emphasis),
            )
        for button, _key in self._themed_buttons:
            button.set_theme(roles)
        if self.training_progress is not None:
            self.training_progress.update_theme(context)
        for metric in self.metrics:
            metric.context = context
            metric.configure(bg=card_bg)
            for child in metric.winfo_children():
                child.configure(bg=card_bg)
                for label in child.winfo_children():
                    label.configure(bg=card_bg)
                    if isinstance(label, tk.Label):
                        label.configure(
                            fg=context.resolve_color("text_primary" if label is metric._value_label else "text_muted"),
                            font=context.resolve_font(
                                context.tokens.font_size_headline if label is metric._value_label
                                else context.tokens.font_size_small,
                                "bold" if label is metric._value_label else "normal",
                            ),
                        )
            if metric._text_label is not None:
                metric._text_label.configure(text=metric.label_str, fg=context.resolve_color("text_muted"))
        self.preview.set_theme(self.app.theme)
        self.daily_preview.set_theme(self.app.theme)
        self.daily_action.set_theme(roles)
        self.trust.configure(bg=context.resolve_color("canvas_bg"), fg=context.resolve_color("text_muted"))
        for key, (dot, detail, status, state) in self.device_rows.items():
            dot.configure(bg=card_bg)
            detail.configure(bg=card_bg, fg=context.resolve_color("text_muted"), font=context.resolve_font(9, "normal"))
            status.configure(bg=card_bg, fg=context.resolve_color("text_primary"))
            self._paint_dot(dot, state)

    def refresh(self):
        app = self.app
        game_view = app.controller.view()
        active = (
            game_view.can_undo or game_view.can_redo or game_view.clock is not None
            or app._saved_session is not None
        )
        engine_ready, engine_name = self._engine_status()
        self._refresh_status(engine_ready, engine_name)
        action_key = (
            "home.hero.continue" if active else
            "home.hero.start_bot" if engine_ready else
            "home.hero.configure_engine"
        )
        self.primary_action.set_text(app.t(action_key))
        intro_key = (
            "home.hero.active_intro" if active else
            "home.hero.ready_intro" if engine_ready else
            "home.hero.setup_intro"
        )
        self._hero_intro_key = intro_key
        self.intro.configure(text=app.t(intro_key))
        self.hero_status.configure(
            text=app.t("home.hero.current_position" if active else
                       "home.hero.starting_position"),
        )
        self.preview.set_position(game_view.state, self.hero_status.cget("text"))

        self.library_description.configure(text=app.t("home.library.description"))
        self.training_description.configure(text=app.t("home.training.description"))
        self.progress_empty.configure(text=app.t("home.progress.empty"))
        self.training_empty.configure(text=app.t("home.training.start_hint"))
        try:
            self.dashboard_view = build_dashboard_view(
                app.db,
                active_game_label=app.t("home.hero.continue") if active else None,
            ) if app.db is not None else None
        except (StorageError, sqlite3.Error):
            self.dashboard_view = None
            self.library_description.configure(text=app.t("home.data_unavailable"))
            self.progress_empty.configure(text=app.t("home.data_unavailable"))
            self.training_description.configure(text=app.t("home.data_unavailable"))
            self.training_progress.pack_forget()
            self.training_empty.configure(text=app.t("home.data_unavailable"))
            self.training_empty.pack(fill="x")
            self.metrics_container.pack_forget()
            self.progress_empty.pack(fill="x")
            return

        if self.dashboard_view is None:
            self.training_description.configure(text=app.t("home.data_unavailable"))
            self.training_progress.pack_forget()
            self.training_empty.configure(text=app.t("home.data_unavailable"))
            self.training_empty.pack(fill="x")
            self.metrics_container.pack_forget()
            self.progress_empty.pack(fill="x")
            return
        view = self.dashboard_view
        attempted = view.learning.overall.graded
        solved = view.learning.overall.solved
        self.training_progress.label = (
            app.t("home.puzzle_ratio", solved=solved, attempted=attempted)
            if attempted else app.t("home.puzzles_solved")
        )
        self.training_progress.maximum = attempted
        if attempted:
            if not self.training_progress.winfo_manager():
                self.training_progress.pack(fill="x", pady=(0, 8), before=self.training_empty)
            self.training_progress.set_value(solved)
            self.training_empty.pack_forget()
        else:
            self.training_progress.pack_forget()
            self.training_empty.pack(fill="x")
        game_count = view.recent_games.total_count
        if game_count or solved:
            self.progress_empty.pack_forget()
            self.metrics[0].update_value(game_count)
            self.metrics[1].update_value(solved)
            if not self.metrics_container.winfo_manager():
                self.metrics_container.pack(fill="x")
        else:
            self.metrics_container.pack_forget()
            self.progress_empty.pack(fill="x")


class ConnectedLearningWorkspace(ScrollPane):
    """Real local training overview backed by the existing learning aggregates."""

    def __init__(self, master, app):
        super().__init__(master, app.theme.window)
        self.app = app
        self._themed_labels = []
        self._themed_frames = []
        self._themed_buttons = []
        self._cards = {}
        self._build()

    def _build(self):
        app = self.app
        context = bento_context(app, self)
        self.context = context

        header = tk.Frame(self.content, bg=app.theme.window)
        header.pack(fill="x", padx=20, pady=(20, 14))
        eyebrow = tk.Label(
            header, text=app.t("learning.workspace.eyebrow"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9, "bold"),
        )
        eyebrow.pack(anchor="w")
        title = tk.Label(
            header, text=app.t("learning.workspace.title"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_primary"),
            font=context.resolve_font(28, "bold"),
        )
        title.pack(anchor="w", pady=(3, 0))
        intro = tk.Label(
            header, text=app.t("learning.workspace.intro"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_muted"),
            font=context.resolve_font(11),
            wraplength=760,
        )
        intro.pack(anchor="w", pady=(3, 0))
        self.header_labels = ((eyebrow, "learning.workspace.eyebrow"), (title, "learning.workspace.title"),
                              (intro, "learning.workspace.intro"))

        grid = BentoGrid(self.content, context)
        grid.pack(fill="x", padx=20, pady=(0, 20))
        card_specs = (
            ("continue", "learning.workspace.continue", "featured", 2, 4),
            ("progress", "learning.workspace.progress", "standard", 1, 2),
            ("due", "learning.workspace.due", "standard", 1, 2),
            ("personal", "learning.workspace.personal", "standard", 1, 2),
            ("explore", "learning.workspace.explore", "standard", 2, 4),
            ("activity", "learning.workspace.activity", "standard", 1, 2),
        )
        for order, (key, title_key, variant, span, weight) in enumerate(card_specs):
            card = BentoCard(
                grid,
                context,
                spec=BentoCardSpec(key, title=app.t(title_key), variant=variant,
                                   span=span, order=order, weight=weight),
            )
            self._cards[key] = card
            grid.add_card(card)

        self.continue_label = self._label(self._cards["continue"].body, "learning.workspace.empty_chain")
        self.continue_button = self._button(
            self._cards["continue"].body, "learning.workspace.continue_action",
            self._continue_training, "accent",
        )

        progress_body = self._cards["progress"].body
        progress_row = tk.Frame(progress_body, bg=context.resolve_color("card_bg"))
        progress_row.pack(fill="x")
        progress_row.columnconfigure((0, 1), weight=1, uniform="learning-progress")
        self.progress_solved = BentoMetric(progress_row, context, value="0",
                                           label=app.t("learning.workspace.solved"))
        self.progress_solved.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.progress_due = BentoMetric(progress_row, context, value="0",
                                        label=app.t("learning.workspace.due_count"))
        self.progress_due.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        due_body = self._cards["due"].body
        self.due_label = self._label(due_body, "learning.workspace.due_empty")
        self.due_button = self._button(
            due_body, "learning.review", lambda: app._create_learning_chain(ChainKind.REVIEW), "accent",
        )

        personal_body = self._cards["personal"].body
        self.personal_label = self._label(personal_body, "learning.workspace.personal_empty")
        self.personal_button = self._button(
            personal_body, "learning.collection", app._open_personal_collection,
        )

        explore_body = self._cards["explore"].body
        explore_row = tk.Frame(explore_body, bg=context.resolve_color("card_bg"))
        explore_row.pack(fill="x")
        for column, (key, callback) in enumerate((
            ("learning.daily", lambda: app._create_learning_chain(ChainKind.MIXED)),
            ("learning.collection", app._open_personal_collection),
            ("learning.puzzle_lab", app.open_puzzle_lab),
            ("learning.endgames", app._open_endgame_lab),
            ("learning.openings", app._open_opening_lab),
        )):
            button = self._button(explore_row, key, callback, pack=False)
            button.grid(row=0, column=column, sticky="ew", padx=(0, 8), pady=4)
            explore_row.columnconfigure(column, weight=1)

        activity_body = self._cards["activity"].body
        self.activity_label = self._label(activity_body, "learning.workspace.activity_empty")

        self.refresh()

    def _label(self, master, key):
        label = tk.Label(
            master, text=self.app.t(key), justify="left", anchor="w", wraplength=420,
            bg=self.context.resolve_color("card_bg"), fg=self.context.resolve_color("text_muted"),
            font=self.context.resolve_font(10),
        )
        label.pack(fill="x", pady=(0, 8))
        self._themed_labels.append((label, key))
        return label

    def _button(self, parent, key, callback, role="neutral", *, pack=True):
        button = self.context.make_button(parent, self.app.t(key), callback, role)
        if pack:
            button.pack(anchor="w", pady=(4, 0))
        self._themed_buttons.append((button, key))
        return button

    def _continue_training(self):
        app = self.app
        if app.db is None:
            return
        if app._chain is not None:
            chain_id = app._chain.checkpoint().chain_id
            chain = next((item for item in app.db.training_chains() if item.chain_id == chain_id), None)
            if chain is not None and app._activate_learning_chain(chain):
                return
        for chain in app.db.training_chains():
            if app.db.load_training_checkpoint(chain.chain_id) is not None:
                if app._activate_learning_chain(chain):
                    return
        app._create_learning_chain(ChainKind.MIXED)

    def set_theme(self, roles):
        context = bento_context(self.app, self)
        self.context = context
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        for label, _key in self.header_labels:
            label.configure(bg=context.resolve_color("canvas_bg"))
        for label, _key in self._themed_labels:
            label.configure(
                bg=context.resolve_color("card_bg"),
                fg=context.resolve_color("text_muted"),
                font=context.resolve_font(10),
            )
        for button, _key in self._themed_buttons:
            button.set_theme(roles)
        self.refresh()

    def refresh(self):
        app = self.app
        for label, key in self.header_labels:
            label.configure(text=app.t(key))
        for label, key in self._themed_labels:
            label.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            button.set_text(app.t(key))

        if app.db is None:
            self.continue_label.configure(text=app.t("learning.workspace.data_unavailable"))
            self.due_label.configure(text=app.t("learning.workspace.data_unavailable"))
            self.personal_label.configure(text=app.t("learning.workspace.data_unavailable"))
            self.activity_label.configure(text=app.t("learning.workspace.data_unavailable"))
            return

        history = tuple(app.db.training_attempts())
        stats = learning_statistics(history)
        review = review_summary(history, now=datetime.now().astimezone())
        personal_count = len(tuple(app.db.personal_exercises(include_archived=False)))
        due_count = len(review.now)
        chains = tuple(app.db.training_chains())

        self.progress_solved.update_value(stats.overall.solved)
        self.progress_due.update_value(due_count)
        self.due_label.configure(
            text=app.t("learning.workspace.due_count_text", count=due_count)
            if due_count else app.t("learning.workspace.due_empty"),
        )
        self.personal_label.configure(
            text=app.t("learning.workspace.personal_count", count=personal_count)
            if personal_count else app.t("learning.workspace.personal_empty"),
        )

        chain_name = None
        if app._chain is not None:
            chain_id = app._chain.checkpoint().chain_id
            chain_name = next((chain.name_key for chain in chains if chain.chain_id == chain_id), None)
        if chain_name is None:
            for chain in chains:
                if app.db.load_training_checkpoint(chain.chain_id) is not None:
                    chain_name = chain.name_key
                    break
        self.continue_label.configure(
            text=chain_name or app.t("learning.workspace.empty_chain"),
        )

        weaknesses = weakness_profile(stats)
        priorities = tuple(item.theme for item in weaknesses if item.priority in {"high", "observe"})
        if priorities:
            self.activity_label.configure(
                text=app.t(
                    "learning.workspace.priority_text",
                    themes=", ".join(app.t.puzzle_theme_label(theme) for theme in priorities[:3]),
                )
            )
        elif history:
            latest = max(history, key=lambda attempt: attempt.recorded_at)
            self.activity_label.configure(
                text=app.t(
                    "learning.workspace.recent_activity",
                    date=latest.recorded_at.date().isoformat(),
                    status=latest.status.value,
                )
            )
        else:
            self.activity_label.configure(text=app.t("learning.workspace.activity_empty"))

    def on_show(self):
        self.refresh()


class StudyWorkspace(tk.Frame):
    """Integrated local study library and editor workspace."""

    def __init__(self, master, app):
        super().__init__(master, background=app.theme.window)
        self.app = app
        self._themed_labels = []
        self._themed_buttons = []
        self._studies = {}
        self._selected_study_id = None
        self.context = bento_context(app, self)
        self.grid_columnconfigure(0, weight=0, minsize=260)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_library()
        self.editor_host = ttk.Frame(self, style="Glide.TFrame")
        self.editor_host.grid(row=0, column=1, sticky="nsew")
        self.editor = None
        self._ensure_editor()
        self.refresh()

    def _ensure_editor(self):
        if self.editor is None and self.app.db is not None:
            from .study_dialog import StudyDialog

            self.editor = StudyDialog(
                self.app, parent=self.editor_host, embedded=True, show_catalog=False,
                on_library_change=self._library_changed,
            )

    def _build_library(self):
        app = self.app
        library = ttk.Frame(self, padding=10, style="Glide.TFrame")
        library.grid(row=0, column=0, sticky="nsew")
        library.columnconfigure(0, weight=1)
        library.rowconfigure(5, weight=1)
        library.bind("<Configure>", self._fit_library, add="+")
        self.eyebrow = self._label(library, "study.workspace.eyebrow", size=9, bold=True)
        self.eyebrow.grid(row=0, column=0, sticky="w")
        self.title = self._label(library, "study.workspace.title", size=21, bold=True, color="text_primary")
        self.title.grid(row=1, column=0, sticky="ew", pady=(2, 4))
        self.intro = self._label(library, "study.workspace.intro", size=10)
        self.intro.grid(row=2, column=0, sticky="ew", pady=(0, 8))

        toolbar = ttk.Frame(library, style="Glide.TFrame")
        toolbar.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        toolbar.columnconfigure(0, weight=1)
        self.query = tk.StringVar(self)
        self.search_entry = ttk.Entry(toolbar, textvariable=self.query, style="Glide.TEntry")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.search_entry.bind("<Return>", lambda _event: self.refresh())
        self.search_button = ttk.Button(toolbar, text=app.t("study.search"), command=self.refresh)
        self.search_button.grid(row=0, column=1, sticky="ew")
        self.archived = tk.BooleanVar(self)
        self.favorites = tk.BooleanVar(self)
        self.archived_check = ttk.Checkbutton(
            toolbar, text=app.t("study.workspace.include_archived"),
            variable=self.archived, command=self.refresh,
        )
        self.archived_check.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.favorites_check = ttk.Checkbutton(
            toolbar, text=app.t("study.workspace.favorites"),
            variable=self.favorites, command=self.refresh,
        )
        self.favorites_check.grid(row=1, column=1, sticky="w", pady=(4, 0))

        columns = ("games", "nodes", "updated")
        self.tree = ttk.Treeview(
            library, columns=columns, show="tree headings", height=8, selectmode="browse",
        )
        self.tree.heading("#0", text=app.t("study.workspace.name"))
        self.tree.column("#0", width=220, minwidth=120, stretch=True)
        for column, key, width in (
            ("games", "study.workspace.games", 54),
            ("nodes", "study.workspace.positions", 60),
            ("updated", "study.workspace.updated", 82),
        ):
            self.tree.heading(column, text=app.t(key))
            self.tree.column(column, width=width, minwidth=48, stretch=False, anchor="w")
        self.tree_scroll = ttk.Scrollbar(library, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree.grid(row=5, column=0, sticky="nsew")
        self.tree_scroll.grid(row=5, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", lambda _event: self._show_selection())
        self.tree.bind("<Double-1>", lambda _event: self._open_selected())
        self.tree.bind("<Return>", lambda _event: self._open_selected())
        self.tree.bind("<KP_Enter>", lambda _event: self._open_selected())

        self.detail = ttk.Label(library, style="Glide.TLabel", wraplength=240, justify="left")
        self.detail.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(8, 4))
        self.status = ttk.Label(library, style="Glide.TLabel", wraplength=240, justify="left")
        self.status.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        actions = ttk.Frame(library, style="Glide.TFrame")
        actions.grid(row=8, column=0, columnspan=2, sticky="ew")
        entries = (
            ("study.workspace.open", self._open_selected, "accent"),
            ("study.workspace.create", self._new, "neutral"),
            ("study.details", self._details, "neutral"),
            ("study.favorite", self._favorite, "neutral"),
            ("study.archive", self._archive, "neutral"),
            ("study.duplicate", self._duplicate, "neutral"),
            ("study.delete", self._delete, "neutral"),
            ("study.import_file", self._import, "neutral"),
            ("study.paste_pgn", self._paste_pgn, "neutral"),
            ("study.copy_here", self._accept_incoming, "neutral"),
            ("study.search_games", self._search_games, "neutral"),
            ("study.workspace.openings", app._open_opening_lab, "neutral"),
            ("study.workspace.endgames", app._open_endgame_lab, "neutral"),
            ("study.workspace.position", app._open_position_editor, "neutral"),
            ("study.workspace.analysis", app.open_analysis, "neutral"),
            ("study.workspace.training", app.open_training, "neutral"),
        )
        for index, (key, callback, role) in enumerate(entries):
            self._button(actions, key, callback, role).grid(
                row=index // 2, column=index % 2, sticky="ew", padx=(0, 4), pady=2,
            )
        actions.columnconfigure(0, weight=1)
        actions.columnconfigure(1, weight=1)

    def _label(self, parent, key, *, size=10, bold=False, color="text_muted"):
        label = tk.Label(
            parent, text=self.app.t(key), anchor="w", justify="left",
            bg=self.app.theme.window, fg=self.context.resolve_color(color),
            font=self.context.resolve_font(size, "bold" if bold else "normal"),
        )
        self._themed_labels.append((label, key, size, bold, color))
        return label

    def _fit_library(self, event):
        width = max(1, event.width - 36)
        self.detail.configure(wraplength=width)
        self.status.configure(wraplength=width)

    def _button(self, parent, key, callback, role):
        button = self.context.make_button(parent, self.app.t(key), callback, role)
        self._themed_buttons.append((button, key))
        return button

    def _selected(self):
        selected = self.tree.selection()
        return self._studies.get(selected[0]) if selected else None

    def _show_selection(self):
        study = self._selected()
        if study is None:
            self.detail.configure(text="")
            return
        self._selected_study_id = study.study_id
        parts = [
            f"{study.game_count} {self.app.t('study.workspace.games').lower()}",
            f"{study.node_count} {self.app.t('study.workspace.positions').lower()}",
        ]
        if study.tags:
            parts.append(", ".join(study.tags))
        if study.description:
            parts.append(study.description)
        if study.archived:
            parts.append(self.app.t("study.workspace.archived"))
        if study.favorite:
            parts.append(self.app.t("study.workspace.favorite"))
        self.detail.configure(text=" · ".join(parts))

    def _sync_navigation(self):
        route = self.navigation_route()
        if route is not None:
            self.app.navigation.open(route)

    def _open_selected(self):
        study = self._selected()
        if study is None or self.editor is None:
            return
        self._selected_study_id = study.study_id
        self.editor.open_study(study.study_id, origin="workspace")
        self._sync_navigation()

    def open_study(self, study_id=None, *, game_id=None, node_id=None, incoming=None, origin="workspace"):
        self._ensure_editor()
        if self.editor is None:
            return
        if study_id is not None:
            self._selected_study_id = study_id
        self.editor.open_study(
            study_id, game_id=game_id, node_id=node_id, incoming=incoming, origin=origin,
        )
        self.refresh()
        self._sync_navigation()

    def _with_selected(self, action=None):
        self._open_selected()
        if self.editor is None or self.editor.study is None:
            return
        if action is not None:
            action()

    def _new(self):
        self._ensure_editor()
        if self.editor is not None:
            self.editor._new()

    def _details(self):
        self._with_selected(lambda: self.editor._details())

    def _favorite(self):
        self._with_selected(lambda: self.editor._favorite())

    def _archive(self):
        self._with_selected(lambda: self.editor._archive())

    def _duplicate(self):
        self._with_selected(lambda: self.editor._duplicate())

    def _delete(self):
        self._with_selected(lambda: self.editor._delete())

    def _import(self):
        self._with_selected(lambda: self.editor._import(False))

    def _paste_pgn(self):
        self._with_selected(lambda: self.editor._import(True))

    def _accept_incoming(self):
        if self.editor is not None:
            self.editor._accept_incoming()

    def _search_games(self):
        self._with_selected(lambda: self.editor._search_games())

    def _library_changed(self):
        if self.editor is not None and self.editor.study is not None:
            self._selected_study_id = self.editor.study.study_id
        self.refresh()

    def navigation_route(self):
        return self.editor.navigation_route() if self.editor is not None else None

    def refresh(self):
        app = self.app
        if not hasattr(self, "tree"):
            return
        self._ensure_editor()
        for label, key, _size, _bold, _color in self._themed_labels:
            label.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            button.set_text(app.t(key))
        self.search_button.configure(text=app.t("study.search"))
        self.archived_check.configure(text=app.t("study.workspace.include_archived"))
        self.favorites_check.configure(text=app.t("study.workspace.favorites"))
        for column, key in (
            ("#0", "study.workspace.name"),
            ("games", "study.workspace.games"),
            ("nodes", "study.workspace.positions"),
            ("updated", "study.workspace.updated"),
        ):
            self.tree.heading(column, text=app.t(key))
        selection = self.tree.selection()
        if selection:
            self._selected_study_id = selection[0]
        self.tree.delete(*self.tree.get_children())
        self._studies.clear()
        if app.db is None:
            self.status.configure(text=app.t("study.workspace.unavailable"))
            self.detail.configure(text="")
            return
        try:
            studies = list(app.db.studies.summaries(
                text=self.query.get().strip(),
                archived=self.archived.get(),
                favorites=self.favorites.get(),
                limit=100,
            ))
            if (self._selected_study_id
                    and all(item.study_id != self._selected_study_id for item in studies)):
                try:
                    studies.insert(0, app.db.studies.get(self._selected_study_id))
                except (StorageError, sqlite3.Error, ValueError):
                    self._selected_study_id = None
        except (StorageError, sqlite3.Error, ValueError) as error:
            self.status.configure(text=app.t("study.workspace.load_error", error=error))
            self.detail.configure(text="")
            return
        self.status.configure(
            text=app.t("study.workspace.count", count=len(studies))
            if studies else app.t("study.workspace.empty"),
        )
        for study in studies:
            self._studies[study.study_id] = study
            title = ("★ " if study.favorite else "") + study.title
            if study.archived:
                title += f" · {app.t('study.workspace.archived')}"
            self.tree.insert(
                "", "end", iid=study.study_id, text=title,
                values=(study.game_count, study.node_count, study.modified_at[:10]),
            )
        if studies:
            selected = next(
                (study for study in studies if study.study_id == self._selected_study_id),
                studies[0],
            )
            self._selected_study_id = selected.study_id
            self.tree.selection_set(selected.study_id)
            self._show_selection()
        else:
            self.detail.configure(text="")

    def set_theme(self, roles):
        self.context = bento_context(self.app, self)
        self.configure(bg=roles["bg"])
        for label, _key, size, bold, color in self._themed_labels:
            label.configure(
                bg=self.app.theme.window,
                fg=self.context.resolve_color(color),
                font=self.context.resolve_font(size, "bold" if bold else "normal"),
            )
        for button, _key in self._themed_buttons:
            button.set_theme(roles)
        if self.editor is not None:
            self.editor.board.set_theme(self.app.theme)
        self.refresh()

    def on_show(self):
        self.refresh()


class AnalysisStudio(ScrollPane):
    """Synchronized saved-game, position, evaluation and critical-moment workspace."""

    def __init__(self, master, app):
        super().__init__(master, app.theme.window)
        self.app = app
        self.game = None
        self.progress = None
        self.source_game_id = None
        self.study_context = None
        self.report_job_id = None
        self.index = 0
        self.positions = ()
        self.active_variant_index = 0
        self._coach_generation = 0
        self._coach_job = None
        self._coach_cancel_event: Event | None = None
        self._coach_queue = background.TaskQueue(self, workers=1, max_pending=1, poll_ms=30)
        self.bind("<Destroy>", self._close_coach_queue, add="+")
        self._build()

    def _build(self):
        app = self.app
        context = bento_context(app, self)
        self.context = context

        header = tk.Frame(self.content, bg=app.theme.window)
        header.pack(fill="x", padx=20, pady=(20, 14))
        self.eyebrow = tk.Label(
            header, text=app.t("analysis.workspace.eyebrow"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9, "bold"),
        )
        self.eyebrow.pack(anchor="w")
        self.title = tk.Label(
            header, text=app.t("analysis.workspace.title"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_primary"),
            font=context.resolve_font(28, "bold"),
        )
        self.title.pack(anchor="w", pady=(3, 0))
        self.intro = tk.Label(
            header, text=app.t("analysis.workspace.intro"), anchor="w",
            bg=app.theme.window, fg=context.resolve_color("text_muted"),
            font=context.resolve_font(11),
            wraplength=760,
        )
        self.intro.pack(anchor="w", pady=(3, 0))
        self.source_context_label = tk.Label(
            header, text="", anchor="w", bg=app.theme.window,
            fg=context.resolve_color("text_muted"), font=context.resolve_font(10),
        )
        self.source_context_label.pack(anchor="w", pady=(4, 0))

        actions = tk.Frame(header, bg=app.theme.window)
        actions.pack(fill="x", pady=(10, 0))
        self.saved_button = context.make_button(
            actions, app.t("analysis.workspace.saved_game"), self.open_saved_game, "primary",
        )
        self.saved_button.pack(side="left", padx=(0, 8))
        self.archive_button = context.make_button(
            actions, app.t("analysis.archive"), self.open_saved_analysis, "secondary",
        )
        self.archive_button.pack(side="left", padx=(0, 8))
        self.current_button = context.make_button(
            actions, app.t("analysis.workspace.current_game"), self.open_current_game, "neutral",
        )
        self.current_button.pack(side="left", padx=(0, 8))
        self.position_button = context.make_button(
            actions, app.t("analysis.position"), self.analyze_loaded_position, "neutral",
        )
        self.position_button.pack(side="left")

        grid = BentoGrid(self.content, context)
        grid.pack(fill="x", padx=20, pady=(0, 20))
        specs = (
            ("board", "analysis.workspace.board", "featured", 2, 4),
            ("inspector", "analysis.workspace.inspector", "standard", 1, 2),
            ("graph", "analysis.workspace.graph", "standard", 2, 4),
        )
        self.cards = {}
        for order, (key, title_key, variant, span, weight) in enumerate(specs):
            card = BentoCard(
                grid, context,
                spec=BentoCardSpec(
                    key, title=app.t(title_key), variant=variant,
                    span=span, order=order, weight=weight,
                ),
            )
            self.cards[key] = card
            grid.add_card(card)

        board_body = self.cards["board"].body
        board_body.grid_columnconfigure(0, weight=3)
        board_body.grid_columnconfigure(1, weight=1)
        board_body.grid_rowconfigure(0, weight=1)
        board_frame = tk.Frame(board_body, bg=context.resolve_color("card_bg"))
        board_frame.grid(row=0, column=0, sticky="nsew")
        board_frame.grid_rowconfigure(0, weight=1)
        board_frame.grid_columnconfigure(0, weight=1)
        self.board = BoardCanvas(
            board_frame, lambda _moves: None, renderer=app.board.renderer,
            artwork=app._board_artwork, translator=app.t, theme=app.theme,
        )
        self.board.configure(width=440, height=440)
        self.board.grid(row=0, column=0, sticky="nsew")

        move_frame = tk.Frame(board_body, bg=context.resolve_color("card_bg"))
        move_frame.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        move_frame.grid_rowconfigure(1, weight=1)
        move_frame.grid_columnconfigure(0, weight=1)
        move_label = tk.Label(
            move_frame, text=app.t("analysis.workspace.moves"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10, "bold"),
        )
        move_label.grid(row=0, column=0, sticky="ew")
        self.move_list = tk.Listbox(
            move_frame, exportselection=False, selectmode=tk.BROWSE,
            background=app.theme.paper, foreground=app.theme.ink,
            selectbackground=app.theme.selection, selectforeground=app.theme.selection_text,
            highlightthickness=1, highlightbackground=app.theme.line,
            font=context.resolve_font(10),
        )
        self.move_list.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
        scrollbar = ttk.Scrollbar(move_frame, orient="vertical", command=self.move_list.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=(4, 0))
        self.move_list.configure(yscrollcommand=scrollbar.set)
        self.move_list.bind("<<ListboxSelect>>", self._select_move)

        nav = tk.Frame(move_frame, bg=context.resolve_color("card_bg"))
        nav.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        for column in (0, 1, 2):
            nav.grid_columnconfigure(column, weight=1)
        self.first_button = context.make_button(nav, app.t("replay.start"), lambda: self.show_ply(0), "neutral")
        self.previous_button = context.make_button(nav, app.t("replay.previous"), lambda: self.show_ply(self.index - 1), "neutral")
        self.next_button = context.make_button(nav, app.t("replay.next"), lambda: self.show_ply(self.index + 1), "neutral")
        self.first_button.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.previous_button.grid(row=0, column=1, sticky="ew", padx=4)
        self.next_button.grid(row=0, column=2, sticky="ew", padx=(4, 0))
        self.move_label = move_label

        inspector = self.cards["inspector"].body
        self.engine_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_engine"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        self.engine_label.pack(fill="x", pady=(0, 8))
        self.moment_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_moments"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        self.moment_label.pack(fill="x", pady=(0, 8))
        self.variant_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_variants"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        self.variant_label.pack(fill="x", pady=(0, 8))
        self.variant_choice = ttk.Combobox(
            inspector,
            state="readonly",
            values=(),
            textvariable=tk.StringVar(inspector),
        )
        self.variant_choice.pack(fill="x", pady=(0, 8))
        self.variant_choice.bind("<<ComboboxSelected>>", self._select_variant)
        self.original_button = context.make_button(
            inspector, app.t("analysis.workspace.original_position"),
            lambda: self.show_ply(self.index), "neutral",
        )
        self.original_button.pack(anchor="w", pady=(0, 8))
        self.train_button = context.make_button(
            inspector, app.t("analysis.workspace.save_training"), self.save_critical_position,
            "accent",
        )
        self.train_button.pack(anchor="w")
        ttk.Separator(inspector, orient="horizontal").pack(fill="x", pady=(12, 8))
        self.coach_heading = tk.Label(
            inspector, text=app.t("coach.inspector.title"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_primary"),
            font=context.resolve_font(11, "bold"),
        )
        self.coach_heading.pack(fill="x", pady=(0, 4))
        self.coach_status = tk.Label(
            inspector, text=app.t("coach.inspector.idle"), anchor="w", justify="left",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9), wraplength=420,
        )
        self.coach_status.pack(fill="x", pady=(0, 6))
        coach_actions = ttk.Frame(inspector, style="Glide.TFrame")
        coach_actions.pack(fill="x", pady=(0, 6))
        self.coach_explain_button = context.make_button(
            coach_actions, app.t("coach.inspector.explain"), self._start_coach_explanation, "accent",
        )
        self.coach_explain_button.pack(side="left", padx=(0, 6))
        self.coach_settings_button = context.make_button(
            coach_actions, app.t("coach.inspector.settings"), app._open_coach_setup, "neutral",
        )
        self.coach_settings_button.pack(side="left")
        coach_output_frame = ttk.Frame(inspector, style="Glide.TFrame")
        coach_output_frame.pack(fill="x")
        self.coach_output = tk.Text(
            coach_output_frame, height=6, wrap="word", state="disabled", takefocus=True,
            background=app.theme.paper, foreground=app.theme.ink,
            insertbackground=app.theme.ink, highlightthickness=1,
            highlightbackground=app.theme.line, relief="flat",
            font=context.resolve_font(9),
        )
        coach_scrollbar = ttk.Scrollbar(coach_output_frame, orient="vertical", command=self.coach_output.yview)
        self.coach_output.configure(yscrollcommand=coach_scrollbar.set)
        self.coach_output.pack(side="left", fill="x", expand=True)
        coach_scrollbar.pack(side="right", fill="y")
        self._set_coach_output(app.t("coach.inspector.empty"))

        graph_body = self.cards["graph"].body
        self.graph_status = tk.Label(
            graph_body, text=app.t("analysis.workspace.graph_empty"),
            anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        self.graph_status.pack(fill="x", pady=(0, 8))
        self.graph = LineChart(
            graph_body, [series("evaluation", app.t("analysis.workspace.evaluation"), [], unit="cp")],
            context=context, height=190, on_select=self._select_graph_point,
        )
        self.graph.pack(fill="x")
        self.refresh()

    def set_theme(self, roles):
        context = bento_context(self.app, self)
        self.context = context
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        self.board.set_theme(self.app.theme)
        self.source_context_label.configure(
            bg=self.app.theme.window, fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        self.graph.update_theme(context)
        self.coach_output.configure(
            background=self.app.theme.paper,
            foreground=self.app.theme.ink,
            insertbackground=self.app.theme.ink,
            highlightbackground=self.app.theme.line,
        )
        self.refresh()

    def refresh(self):
        app = self.app
        self.eyebrow.configure(text=app.t("analysis.workspace.eyebrow"))
        self.title.configure(text=app.t("analysis.workspace.title"))
        self.intro.configure(text=app.t("analysis.workspace.intro"))
        self.saved_button.set_text(app.t("analysis.workspace.saved_game"))
        self.archive_button.set_text(app.t("analysis.archive"))
        self.current_button.set_text(app.t("analysis.workspace.current_game"))
        self.position_button.set_text(app.t("analysis.position"))
        self.original_button.set_text(app.t("analysis.workspace.original_position"))
        self.coach_heading.configure(text=app.t("coach.inspector.title"))
        self.coach_explain_button.set_text(app.t("coach.inspector.explain"))
        self.coach_settings_button.set_text(app.t("coach.inspector.settings"))
        if self._coach_job is None:
            self.coach_status.configure(text=app.t("coach.inspector.idle"))
        self._refresh_empty_position()

    def open_saved_game(self):
        app = self.app
        if app.db is None:
            self.graph_status.configure(text=app.t("save.unavailable"))
            return
        rows = app.db.game_summaries(limit=50)
        if not rows:
            self.graph_status.configure(text=app.t("analysis.workspace.no_saved_games"))
            return
        labels = [f"#{row.id} · {row.white}–{row.black} · {row.result}" for row in rows]
        selected = app._choose_item(app.t("library.games"), labels, app.t("library.open"), searchable=True)
        if selected is None:
            return
        saved = app.db.load_game(rows[selected].id)
        self.source_game_id = saved.id
        self.set_game(saved.to_game())

    def open_saved_analysis(self):
        app = self.app
        if app.db is None:
            return
        reports = app.db.analysis_reports()
        if not reports:
            self.graph_status.configure(text=app.t("analysis.archive_empty"))
            return
        labels = [
            app.t(
                "analysis.archive_entry",
                id=item.source_game_id,
                date=item.created_utc[:16].replace("T", " "),
                engine=item.engine_name,
                count=item.position_count,
            )
            for item in reports
        ]
        selected = app._choose_item(app.t("analysis.archive"), labels, app.t("analysis.archive_open"), searchable=True)
        if selected is None:
            return
        game_id, progress = app.db.load_analysis_report(reports[selected].run_id)
        self.source_game_id = game_id
        self.report_job_id = progress.job_id
        self.set_game(app.db.load_game(game_id).to_game(), progress)

    def open_current_game(self):
        app = self.app
        from ..engines.analysis import AnalysisMode
        game = app.game
        if app._analyse_game(game, AnalysisMode.GAME):
            progress = app._last_analysis_progress
            if progress is not None:
                self.set_game(game, progress)

    def set_game(self, game: ChessGame, progress: AnalysisProgress | None = None):
        self._invalidate_coach()
        self.game = game
        self.progress = progress
        self.study_context = None
        self.source_context_label.configure(text="")
        self.positions = game.played_positions()
        self.index = 0
        self.move_list.delete(0, tk.END)
        self.move_list.insert(tk.END, self.app.t("replay.start"))
        rules = game.rules
        for position, move in zip(self.positions[:-1], tuple(game.moves), strict=True):
            mark = "." if position.turn is Color.WHITE else "…"
            self.move_list.insert(tk.END, f"{position.fullmove_number}{mark} {to_san(position, move, rules)}")
        self.show_ply(0)
        if progress is not None:
            self._set_progress(progress)
        else:
            self._refresh_empty_position()

    def set_study_position(
        self,
        game: ChessGame,
        *,
        study_id: str,
        study_title: str,
        game_id: str,
        node_id: str,
        revision: int,
        progress: AnalysisProgress | None = None,
    ) -> None:
        if not isinstance(game, ChessGame):
            raise TypeError("A study position must be a validated chess game path.")
        if progress is not None and (
            progress.status is not JobStatus.COMPLETED
            or len(progress.results) != 1
            or (progress.results[0].initial_fen, progress.results[0].history)
            != (to_fen(game.initial_state), tuple(game.moves))
        ):
            raise ValueError("Study analysis provenance does not match the selected path.")
        self.set_game(game, progress)
        self.source_game_id = None
        self.study_context = {
            "study_id": study_id,
            "study_title": study_title,
            "game_id": game_id,
            "node_id": node_id,
            "revision": revision,
            "fen": to_fen(game.state),
        }
        self.source_context_label.configure(
            text=self.app.t("analysis.workspace.study_source", study=study_title),
        )
        self.show_ply(len(game.moves))

    def analyze_loaded_position(self) -> None:
        if self.game is None:
            return
        from ..engines.analysis import AnalysisMode

        game = self.game
        source = self.study_context
        if not self.app._analyse_game(game, AnalysisMode.POSITION):
            return
        progress = self.app._last_analysis_progress
        if progress is None:
            return
        if source is not None and self.app.db is not None:
            try:
                study_game = self.app.db.studies.load_game(source["game_id"])
                self.app.db.studies.save_analysis(study_game, source["node_id"], progress)
            except (StorageError, sqlite3.Error, ValueError) as error:
                self.graph_status.configure(text=self.app.t("analysis.archive_error", error=error))
        self.set_game(game, progress)
        self.show_ply(len(game.moves))
        if source is not None:
            self.study_context = source
            self.source_context_label.configure(
                text=self.app.t("analysis.workspace.study_source", study=source["study_title"]),
            )

    def show_ply(self, index: int):
        if not self.game:
            return
        self._invalidate_coach()
        self.index = min(max(0, index), len(self.game.moves))
        self.active_variant_index = 0
        state = self.positions[self.index]
        move = tuple(self.game.moves)[self.index - 1] if self.index else None
        self.board.set_position(state, (), move, self.game.rules.is_in_check(state))
        self.move_list.selection_clear(0, tk.END)
        self.move_list.selection_set(self.index)
        self.move_list.see(self.index)
        self.first_button.configure(state="normal" if self.index else "disabled")
        self.previous_button.configure(state="normal" if self.index else "disabled")
        self.next_button.configure(state="normal" if self.index < len(self.game.moves) else "disabled")
        if self.progress is not None:
            self.graph.select(f"ply:{self.index}", notify=False)
            result = next(
                (item for item in self.progress.results if len(item.history) == self.index),
                None,
            )
            if result is not None and result.lines:
                lines = []
                choices = []
                for line in result.lines:
                    score = line.evaluation
                    display = "?"
                    if score is not None:
                        bound = "≥" if score.bound.value == "lower" else "≤" if score.bound.value == "upper" else ""
                        display = (
                            f"M{score.value:+d}" if score.kind.value == "mate"
                            else f"{bound}{score.value / 100:+.2f}"
                        )
                    moves = " ".join(move.to_uci() for move in line.moves)
                    lines.append(f"#{line.rank} · {display} · {moves}")
                    choices.append(f"#{line.rank} · {display}")
                self.variant_label.configure(text="\n".join(lines))
                self.variant_choice.configure(values=tuple(choices))
                if combobox_index(self.variant_choice) < 0:
                    self.variant_choice.current(0)
            else:
                self.variant_choice.configure(values=())

    def _select_move(self, _event=None):
        selected = self.move_list.curselection()
        if selected:
            self.show_ply(selected[0])

    def _select_graph_point(self, element_id: str):
        if element_id.startswith("ply:"):
            try:
                self.show_ply(int(element_id.split(":", 1)[1]))
            except (ChessError, ValueError):
                return

    def _select_variant(self, _event=None):
        if self.game is None or self.progress is None:
            return
        index = combobox_index(self.variant_choice)
        result = next(
            (item for item in self.progress.results if len(item.history) == self.index),
            None,
        )
        if result is None or index < 0 or index >= len(result.lines):
            return
        line = result.lines[index]
        self.active_variant_index = index
        self._invalidate_coach()
        preview = ChessGame(self.game.initial_state)
        try:
            for move in tuple(self.game.moves[:self.index]):
                preview.play(move)
            last_move = None
            for move in line.moves:
                preview.play(move)
                last_move = move
        except Exception:
            return
        self.board.set_position(
            preview.state,
            (),
            last_move,
            preview.rules.is_in_check(preview.state),
        )

    def _set_coach_output(self, text: str) -> None:
        self.coach_output.configure(state="normal")
        self.coach_output.delete("1.0", tk.END)
        self.coach_output.insert("1.0", text)
        self.coach_output.configure(state="disabled")

    def _invalidate_coach(self) -> None:
        self._coach_generation += 1
        was_running = self._coach_job is not None and self._coach_job.state == "running"
        if self._coach_cancel_event is not None:
            self._coach_cancel_event.set()
            self._coach_cancel_event = None
        if self._coach_job is not None:
            self._coach_queue.cancel(self._coach_job)
            self._coach_job = None
        self._coach_queue.cancel_key("analysis-studio-coach")
        if hasattr(self, "coach_explain_button"):
            self.coach_explain_button.configure(state="normal")
        if hasattr(self, "coach_status"):
            self.coach_status.configure(
                text=self.app.t("coach.inspector.discarded" if was_running else "coach.inspector.idle"),
            )
            self._set_coach_output(self.app.t("coach.inspector.empty"))

    def _close_coach_queue(self, event: tk.Event) -> None:
        if event.widget is self:
            if self._coach_cancel_event is not None:
                self._coach_cancel_event.set()
            self._coach_queue.close(wait=False)

    def _start_coach_explanation(self) -> None:
        if self.game is None:
            self.coach_status.configure(text=self.app.t("coach.inspector.no_game"))
            return
        if self._coach_job is not None and self._coach_job.state in ("queued", "running"):
            return
        self._invalidate_coach()
        generation = self._coach_generation
        cancel_event = self._coach_cancel_event = Event()
        app = self.app
        settings = app.settings
        language = getattr(app.t, "locale", None) or "en"
        selected_ply = self.index
        selected_variant = self.active_variant_index
        selected_game = self.game
        snapshot = ChessGame(selected_game.initial_state, rules=selected_game.rules)
        try:
            for move in tuple(selected_game.moves[:selected_ply]):
                snapshot.play(move)
        except ValueError:
            self.coach_status.configure(text=app.t("coach.inspector.invalid_position"))
            return
        result = None
        if self.progress is not None:
            result = next(
                (item for item in self.progress.results if len(item.history) == selected_ply),
                None,
            )
        if result is not None and result.lines:
            if 0 <= selected_variant < len(result.lines):
                line = result.lines[selected_variant]
            else:
                line = result.lines[0]
            result = replace(
                result,
                lines=(line,),
                best_move=line.moves[0] if line.moves else None,
            )
        source_identity = (
            f"study:{self.study_context['study_id']}:{self.study_context['game_id']}:"
            f"{self.study_context['node_id']}"
            if self.study_context is not None else f"game:{self.source_game_id or 'unsaved'}"
        )
        identity = (
            f"{source_identity}:report:{self.report_job_id or 'none'}:ply:{selected_ply}:"
            f"variant:{selected_variant}:fen:{to_fen(snapshot.state)}"
        )
        self.coach_status.configure(text=app.t("coach.inspector.running"))
        self.coach_explain_button.configure(state="disabled")

        def work():
            return app._explain_game_position(
                snapshot,
                result,
                settings=settings,
                language=language,
                context_identity=identity,
                cancel_event=cancel_event,
            )

        def done(explanation) -> None:
            if generation != self._coach_generation:
                return
            self._coach_job = None
            self._coach_cancel_event = None
            self.coach_explain_button.configure(state="normal")
            self.coach_status.configure(
                text=app.t("coach.inspector.status", status=explanation.status.value),
            )
            self._render_coach_explanation(explanation)

        def failed(_error: BaseException) -> None:
            if generation != self._coach_generation:
                return
            self._coach_job = None
            self._coach_cancel_event = None
            self.coach_explain_button.configure(state="normal")
            self.coach_status.configure(text=app.t("coach.inspector.error"))
            self._set_coach_output(app.t("coach.inspector.empty"))

        self._coach_job = self._coach_queue.submit(
            work,
            on_done=done,
            on_error=failed,
            priority=10,
            key="analysis-studio-coach",
        )
        if self._coach_job is None:
            self._coach_cancel_event = None
            self.coach_explain_button.configure(state="normal")
            self.coach_status.configure(text=app.t("coach.inspector.busy"))

    def _render_coach_explanation(self, explanation) -> None:
        app = self.app
        source_key = "coach.inspector.source_model" if explanation.source == "model" else "coach.inspector.source_deterministic"
        lines = [app.t(source_key), "", app.t("coach.inspector.summary"), explanation.summary]
        if explanation.key_idea:
            lines.extend(("", app.t("coach.inspector.key_idea"), explanation.key_idea))
        if explanation.engine_facts:
            lines.extend(("", app.t("coach.inspector.engine"), *explanation.engine_facts))
        if explanation.knowledge_facts:
            lines.extend(("", app.t("coach.inspector.knowledge"), *explanation.knowledge_facts))
        if explanation.calculated_alternative:
            lines.extend(("", app.t("coach.inspector.alternative"), " ".join(explanation.calculated_alternative)))
        if explanation.verified_solution_san:
            lines.extend(("", app.t("puzzle.coach_verified_line"), " ".join(explanation.verified_solution_san)))
        if explanation.tactical_motifs:
            lines.extend(("", app.t("coach.inspector.motifs"), ", ".join(explanation.tactical_motifs)))
        if explanation.learning_prompt:
            lines.extend(("", app.t("coach.inspector.learning_prompt"), explanation.learning_prompt))
        if explanation.caveats:
            lines.extend(("", app.t("coach.inspector.caveats"), *explanation.caveats))
        if explanation.factual_warnings:
            lines.extend(("", app.t("coach.inspector.rejected_claims"), ", ".join(explanation.factual_warnings)))
        self._set_coach_output("\n".join(lines))

    def _set_progress(self, progress: AnalysisProgress):
        view = build_analysis_studio_view(progress)
        engine_version = f" · {view.engine_version}" if view.engine_version else ""
        cached = f" · {view.cached_positions} cached" if view.cached_positions else ""
        self.engine_label.configure(
            text=f"{view.engine_name}{engine_version}{cached}",
        )
        points = []
        mate_labels = []
        for point in view.points:
            if point.centipawns is not None:
                bound = "≥" if point.bound is not None and point.bound.value == "lower" else "≤" if point.bound is not None and point.bound.value == "upper" else ""
                label = f"ply {point.ply}"
                points.append(Point(f"ply:{point.ply}", label, point.centipawns / 100,
                                    meta={"bound": bound}))
            elif point.mate is not None:
                mate_labels.append(f"ply {point.ply}: M{point.mate:+d}")
                points.append(Point(f"ply:{point.ply}", f"ply {point.ply}", None,
                                    meta={"mate": point.mate}))
            else:
                points.append(Point(f"ply:{point.ply}", f"ply {point.ply}", None,
                                    meta={"missing": True}))
        evaluation_series = Series(
            "evaluation",
            self.app.t("analysis.workspace.evaluation"),
            points,
            unit="",
        )
        self.graph.set_data([evaluation_series])
        if mate_labels:
            existing = self.graph_status.cget("text")
            self.graph_status.configure(
                text=f"{existing} · {' · '.join(mate_labels)}"
                if existing else " · ".join(mate_labels)
            )
        if view.critical_moments:
            lines = []
            for moment in view.critical_moments:
                loss = f"{moment.centipawn_loss} cp" if moment.centipawn_loss is not None else moment.category
                lines.append(
                    f"Ply {moment.ply} · {moment.played_move.to_uci()} / "
                    f"{moment.alternative.to_uci()} · {loss}"
                )
            self.moment_label.configure(text="\n".join(lines))
        else:
            self.moment_label.configure(text=self.app.t("analysis.workspace.no_moments"))
        result = progress.results[self.index] if self.index < len(progress.results) else None
        if result is not None and result.lines:
            lines = []
            for line in result.lines:
                score = line.evaluation
                display = "?"
                if score is not None:
                    bound = "≥" if score.bound.value == "lower" else "≤" if score.bound.value == "upper" else ""
                    display = (
                        f"M{score.value:+d}" if score.kind.value == "mate"
                        else f"{bound}{score.value / 100:+.2f}"
                    )
                moves = " ".join(move.to_uci() for move in line.moves)
                lines.append(f"#{line.rank} · {display} · {moves}")
            self.variant_label.configure(text="\n".join(lines))
        else:
            self.variant_label.configure(text=self.app.t("analysis.workspace.no_variants"))
        self.report_job_id = progress.job_id
        self.graph_status.configure(
            text=self.app.t("analysis.workspace.graph_ready", positions=len(progress.results))
        )

    def _refresh_empty_position(self):
        app = self.app
        if not self.game:
            self.engine_label.configure(text=app.t("analysis.workspace.no_engine"))
            self.moment_label.configure(text=app.t("analysis.workspace.no_moments"))
            self.variant_label.configure(text=app.t("analysis.workspace.no_variants"))
            self.graph_status.configure(text=app.t("analysis.workspace.graph_empty"))
        self.first_button.configure(state="normal")
        self.previous_button.configure(state="disabled")
        self.next_button.configure(state="disabled")

    def save_critical_position(self):
        app = self.app
        if app.db is None or self.progress is None or self.report_job_id is None:
            app.interaction_text.set(app.t("analysis.workspace.select_moment"))
            return
        moments = critical_moments(self.progress.results)
        if not moments:
            app.interaction_text.set(app.t("analysis.workspace.no_moments"))
            return
        moment = next((item for item in moments if item.ply == self.index), moments[0])
        result = next((item for item in self.progress.results if len(item.history) == moment.ply), None)
        if result is None:
            app.interaction_text.set(app.t("analysis.workspace.position_unavailable"))
            return
        app.interaction_text.set(app._save_training_position(self.report_job_id, result))

def get_statistics(database):
    if database is None:
        return None
    try:
        return database.statistics()
    except (StorageError, sqlite3.Error):
        return None


def update_training_progress(bar, stats, translate):
    attempted = stats.puzzles_attempted if stats else 0
    solved = stats.puzzles_solved if stats else None
    bar.label = (translate("home.puzzle_ratio", solved=solved, attempted=attempted)
                 if attempted else translate("home.puzzles_solved"))
    bar.maximum = attempted
    bar.set_value(solved if attempted else None)


def software_view(app, *, modal=True, system=False, opener=open_new_tab):
    t = app.t
    dialog = modal_session.create_dialog(app.root, t("home.system" if system else "home.software"),
                                         background=app.theme.window, transient=True)
    remembered = modal_session.remember_focus(app.root, dialog, app.board)
    context = bento_context(app, dialog)
    catalog = software_catalog.load_ecosystem()
    info = software_catalog.system_info(app.root)
    dialog.geometry("900x650")
    dialog.minsize(360, 330)
    close = context.make_button(dialog, t("button.close"), dialog.destroy, "neutral")
    close.pack(side="bottom", anchor="e", padx=12, pady=8)
    if system:
        summary = f"Python {info['python']} · Tk {info['tk']} · Shell {info['glide_shell']} · Bento {info['glide_bento']}"
        tk.Label(dialog, text=summary, bg=app.theme.window, fg=app.theme.ink, justify="left",
                 wraplength=340).pack(anchor="w", padx=12, pady=8)
    pane = ScrollPane(dialog, app.theme.window)
    pane.pack(fill="both", expand=True)
    portfolio = PortfolioView(pane.content, context, catalog, current_id="chess-and-chains",
                              include_current=True, language=t.locale, on_link=opener)
    portfolio.pack(fill="x")
    pane.track_actions(portfolio)
    dialog.portfolio = portfolio

    def finish(_event=None):
        if not getattr(dialog, modal_session.ACTIVE_ATTRIBUTE, False):
            modal_session.return_focus(app.root, dialog, remembered)
        dialog.destroy()
        return "break"

    close.command = finish
    dialog.bind("<Escape>", finish)
    dialog.protocol("WM_DELETE_WINDOW", finish)
    modal_session.bring_to_front(dialog)
    pane.canvas.focus_set()
    if modal:
        modal_session.wait_modal(app.root, dialog)
    return dialog


def component_gallery(app):
    """Render the canonical showcase factories inside the application's Tk root."""
    t = app.t
    dialog = modal_session.create_dialog(app.root, t("home.gallery"), background=app.theme.window,
                                         transient=True)
    dialog.geometry("900x650")
    context = bento_context(app, dialog)
    environment = ShowcaseEnv(dict(context.theme), context.resolve_font, {"bento_context": context})
    registry = ShowcaseRegistry(shell_entries()).extend(bento_entries())
    entries = [entry for entry in registry.entries() if entry.build is not None]
    picker = ttk.Combobox(dialog, values=[f"{entry.framework} · {entry.name}" for entry in entries],
                          state="readonly")
    picker.pack(fill="x", padx=12, pady=12)
    close = context.make_button(dialog, t("button.close"), dialog.destroy, "neutral")
    close.pack(side="bottom", anchor="e", padx=12, pady=8)
    pane = ScrollPane(dialog, app.theme.window)
    pane.pack(fill="both", expand=True)

    def render(_event=None):
        for widget in pane.content.winfo_children():
            widget.destroy()
        index = combobox_selection(picker, len(entries))
        if index is None:
            return
        item = entries[index]
        view = item.build(pane.content, environment)
        view.pack(fill="x", padx=12, pady=12)
        pane.track_actions(view)

    picker.bind("<<ComboboxSelected>>", render)
    picker.current(0)
    render()
    dialog.bind("<Escape>", lambda _event: dialog.destroy())
    picker.focus_set()
    modal_session.wait_modal(app.root, dialog)
