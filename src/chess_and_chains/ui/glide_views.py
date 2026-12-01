# SPDX-License-Identifier: MPL-2.0
"""Glide views for the Chess & Chains home and software catalog."""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import ttk
from webbrowser import open_new_tab
from datetime import datetime

from glide_bento.card import BentoCard
from glide_bento.charts import ProgressBar
from glide_bento.components import BentoMetric
from glide_bento.context import BentoContext
from glide_bento.grid import BentoGrid
from glide_bento.marketing import PortfolioView
from glide_bento.showcase import bento_entries
from glide_bento.specs import BentoCardSpec
from glide_shell import modal_session, software_catalog, window_lifetime
from glide_shell.color_roles import ThemeProvider
from glide_shell.controls import ShellButton
from glide_shell.showcase import ShowcaseEnv, ShowcaseRegistry, shell_entries

from ..application.viewmodels import build_dashboard_view
from ..application.learning_analytics import learning_statistics, review_summary, weakness_profile
from ..engines.bot import EngineConfigError
from ..puzzles.training import ChainKind
from ..storage import StorageError
from .board import screen_cell
from .theme import font_spec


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

    def __init__(self, master, app, *, size=220):
        super().__init__(master, width=size, height=size, highlightthickness=0, takefocus=0)
        self.app = app
        self.position = None
        self.position_label = ""
        self._signature = None
        self._pending = None
        self.scope = window_lifetime.scope_for(self)
        self.bind("<Configure>", self._schedule_draw, add="+")

    def set_position(self, position, label):
        self.position = position
        self.position_label = label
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
            self.position.board, self.app.orientation, size,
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
        orientation = self.app.orientation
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

        self.dashboard = BentoGrid(self.content, context)
        self.dashboard.pack(fill="x")
        self.training_progress = None
        self.training_empty = None
        self.progress_empty = None
        self.metrics = []

        cards = (
            ("play", "home.hero.title", "featured", 2, 4),
            ("training", "home.training.title", "standard", 1, 2),
            ("analysis", "home.analysis", "standard", 1, 2),
            ("library", "home.library", "standard", 1, 2),
            ("openings", "opening.menu", "compact", 1, 1),
            ("progress", "home.progress.title", "compact", 1, 1),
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
        return label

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
            body, "analysis.position", self.app._analyse_position, "accent",
        )
        action.pack(anchor="w")

    def _build_library_card(self, context):
        body = self._cards["library"].body
        self.library_description = self._label(body, "home.library.description", "text_muted", 10)
        self.library_description.pack(fill="x", pady=(0, 8))
        self._button(body, "button.library", self.app._open_library, "accent").pack(anchor="w", pady=(0, 6))
        self._button(body, "home.open_studies", self.app._open_studies).pack(anchor="w")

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
            card.set_header(card.spec.title, card.spec.icon, card.spec.subtitle, card.spec.heading_action)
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

    def refresh(self):
        app = self.app
        game_view = app.controller.view()
        active = (
            game_view.can_undo or game_view.can_redo or game_view.clock is not None
            or app._saved_session is not None
        )
        try:
            engine_ready = not app._configured_engine(app.settings).is_mock
        except (EngineConfigError, KeyError, OSError, ValueError):
            engine_ready = False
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
        item = entries[picker.current()]
        view = item.build(pane.content, environment)
        view.pack(fill="x", padx=12, pady=12)
        pane.track_actions(view)

    picker.bind("<<ComboboxSelected>>", render)
    picker.current(0)
    render()
    dialog.bind("<Escape>", lambda _event: dialog.destroy())
    picker.focus_set()
    modal_session.wait_modal(app.root, dialog)
