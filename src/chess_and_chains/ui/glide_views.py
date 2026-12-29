# SPDX-License-Identifier: MPL-2.0
"""Glide views for the Chess & Chains home and software catalog."""
from __future__ import annotations

from dataclasses import replace
import sqlite3
from threading import Event
import tkinter as tk
from tkinter import font as tkfont, ttk
from webbrowser import open_new_tab
from datetime import datetime

from glide_bento.card import BentoCard
from glide_bento.charts import LineChart
from glide_bento.data import Point, Series, series
from glide_bento.components import BentoActions, BentoMetric
from glide_bento.context import BentoContext
from glide_bento.grid import BentoGrid
from glide_bento.marketing import CatalogLogoProvider, ProductAboutView, default_texts
from glide_bento.showcase import bento_entries
from glide_bento.specs import BentoCardSpec
from glide_bento.tokens import BentoTokens
from glide_shell import background, modal_session, software_catalog, window_lifetime
from glide_shell.software_catalog import AppInfo
from glide_shell.color_roles import ThemeProvider
from glide_shell.custom_controls import ThemedAutoScrollbar
from glide_shell.controls import SIZES, ShellButton
from glide_shell.showcase import ShowcaseEnv, ShowcaseRegistry, shell_entries

from .scroll_routing import ScrollRouter
from ..application.learning_analytics import learning_statistics, review_summary, weakness_profile
from ..application.analysis import build_analysis_studio_view
from ..chess import ChessError, ChessGame, Color, to_fen, to_san
from ..engines.analysis import AnalysisProgress, JobStatus, critical_moments
from ..puzzles.training import ChainKind
from ..storage import StorageError
from .board import screen_cell
from .board import BoardCanvas
from .dialogs import place_dialog
from .theme import font_spec
from .tk_compat import combobox_index, combobox_selection


def shell_roles(palette):
    mode = "dark" if palette.is_dark else "light"
    return ThemeProvider(mode, accent=palette.brand_blue, overrides={mode: {
        "bg": palette.window, "card": palette.paper, "input": palette.paper,
        "input_border": palette.line, "text": palette.ink, "muted": palette.muted_ink,
        "line": palette.line,
    }}).roles()


WORKSPACE_MARGIN = BentoTokens().gap_default  # 12 px; matches app.PANEL_GAP (SPACING[12]) for unified outer alignment (D112)


def bento_context(app, owner, *, button_font=None):
    scale = app.settings.font_scale_choice
    weight = app.settings.font_weight_choice

    def font(size, emphasis, slant="roman"):
        return font_spec(size, emphasis, slant, scale_choice=scale, weight_choice=weight)

    def button(master, text, command, role):
        variant = "primary" if role in {"accent", "primary"} else "secondary"
        return ShellButton(
            master, text, command, roles, variant=variant,
            font=button_font if button_font is not None else font(10, "normal"),
        )

    roles = shell_roles(app.theme)
    tokens = BentoTokens.from_host({"card_radius": app._corner_radius})
    return BentoContext(theme=roles, tokens=tokens, font_provider=font, button_factory=button,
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
        self._piece_images: list[tk.PhotoImage] = []
        self.scope = window_lifetime.scope_for(self)
        self.bind("<Configure>", self._schedule_draw, add="+")
        self.bind("<Destroy>", lambda _event: self._piece_images.clear(), add="+")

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
        self._piece_images.clear()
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
                image = renderer.draw(self, x0 + cell / 2, y0 + cell / 2, cell * 0.9, piece)
                if image is not None:
                    # Tk canvas items do not retain Python PhotoImage objects.
                    self._piece_images.append(image)
        border = self.app.theme.line
        self.create_rectangle(
            x_offset - 1, y_offset - 1,
            x_offset + board_size + 1, y_offset + board_size + 1,
            fill="", outline=border, width=max(1, round(size * 0.006)),
        )


def workspace_card(parent, app, key, *, compact=False):
    """Use one public Bento surface per functional group, outside a planned grid."""
    return BentoCard(parent, bento_context(app, parent), key=key,
                     variant="compact" if compact else "standard")


class ScrollPane(tk.Frame):
    """Fit the content to the viewport width and expose vertical keyboard scrolling."""

    def __init__(self, master, background, *, gutter=True):
        super().__init__(master, bg=background)
        self.canvas = tk.Canvas(self, bg=background, borderwidth=0, highlightthickness=0, takefocus=1)
        # Workspace cards already reserve the trailing margin. Keep the viewport
        # full width and place the Shell thumb entirely inside that free lane.
        if gutter:
            width = BentoTokens().gap_compact
            scrollbar = ThemedAutoScrollbar(self, background, background, background, background,
                                            width=width, radius=width // 2, length=1)
            scrollbar.set_command(self.canvas.yview)
            scrollbar.place(relx=1, x=-(WORKSPACE_MARGIN - width) // 2, rely=0,
                            anchor="ne", relheight=1, width=width)

            def refresh_scrollbar(_event=None):
                style = ttk.Style(self)
                bg = self.canvas.cget("bg")
                scrollbar.set_theme(bg, bg, style.lookup("Glide.Muted.TLabel", "foreground") or "grey",
                                    style.lookup("Glide.TLabel", "foreground") or "black")

            self.canvas.bind("<<ThemeChanged>>", refresh_scrollbar, add="+")
            self.canvas.bind("<Map>", refresh_scrollbar, add="+")
        else:
            scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
            scrollbar.pack(side="right", fill="y")
        self.scrollbar = scrollbar
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.content = tk.Frame(self.canvas, bg=background)
        item = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(item, width=event.width))
        self.content.bind("<Configure>", lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox(item)))
        for key, direction in (("Prior", -1), ("Next", 1)):
            self.canvas.bind(f"<{key}>", lambda _event, delta=direction: self.canvas.yview_scroll(delta, "pages"))
        self.canvas.bind("<Home>", lambda _event: (self.canvas.yview_moveto(0.0), "break")[1])
        self.canvas.bind("<End>", lambda _event: (self.canvas.yview_moveto(1.0), "break")[1])
        ScrollRouter.for_widget(self).register(self.canvas, target=self.canvas)

    def track_actions(self, widget):
        """Reveal focused controls. The wheel needs no per-widget binding any more:
        the window's ScrollRouter reaches every descendant, also ones created later."""
        widget.bind("<FocusIn>", self._reveal_focus, add="+")
        for child in widget.winfo_children():
            self.track_actions(child)

    def _reveal_focus(self, event):
        widget = event.widget
        region = self.canvas.bbox("all")
        if not region or widget is self.canvas:
            return
        y = widget.winfo_rooty() - self.canvas.winfo_rooty()
        delta = min(y, 0) or max(0, y + widget.winfo_height() - self.canvas.winfo_height())
        if delta:
            self.canvas.yview_moveto((self.canvas.canvasy(0) + delta) / max(1, region[3]))


def _wrap_to_widget(label):
    """Let the allocated width drive line wrapping and the requested height."""
    def fit(event):
        padding = label.winfo_pixels(str(label.cget("padx")))
        border = sum(label.winfo_pixels(str(label.cget(key))) for key in ("borderwidth", "highlightthickness"))
        width = max(1, event.width - 2 * (padding + border))
        if label.winfo_pixels(str(label.cget("wraplength"))) != width:
            label.configure(wraplength=width)

    label.configure(justify="left")
    label.bind("<Configure>", fit, add="+")


def _studio_actions(master, context, actions, *, background="card_bg"):
    """Use Bento's left/fill modes according to the actual button requests."""
    strip = BentoActions(master, context, actions=actions)
    color = context.resolve_color(background)
    strip.configure(bg=color)
    for button in strip.buttons:
        button.set_theme(dict(context.theme, card=color))
    gap = context.tokens.gap_compact
    scope = window_lifetime.scope_for(strip)

    def layout():
        width = strip.winfo_width()
        if width <= 1:
            return
        stacked = sum(button.winfo_reqwidth() + gap for button in strip.buttons) > width
        for button in strip.buttons:
            button.pack_configure(side="top" if stacked else "left", fill="x" if stacked else "none",
                                  padx=0 if stacked else (0, gap), pady=(0, gap) if stacked else 0)

    strip.bind("<Configure>", lambda _event: layout(), add="+")
    return strip, lambda: scope.after_idle(layout)


def _fit_studio_button(button, text, font):
    button.configure(height=max(SIZES["medium"], font.metrics("linespace") + 12))
    button.set_text(text)


def _retitle_cards(cards, titles, translator):
    for key, card in cards.items():
        title = translator(titles[key])
        if title != card.spec.title:
            card.spec.title = title
            _wrap_to_widget(card.set_header(title)._title_label)


class _WorkspaceBandAlignment:
    """Equalize single-card lanes in three-column workspace bands.

    Use the pinned planner and each card's natural content height. Local
    spacers preserve the framework's auto-height and native widgets, and
    disappear on narrow layouts. No geometry changes to the shared framework.
    """

    def __init__(self, grid, cards):
        self.grid = grid
        self.cards = cards
        self.scope = window_lifetime.scope_for(grid)
        self.job = None
        self.spacers = {}
        for key, card in cards.items():
            spacer = tk.Frame(card.inner, bg=card.fill_color, height=1,
                              bd=0, highlightthickness=0, takefocus=0)
            self.spacers[key] = spacer
            card.inner.bind("<Configure>", self.schedule, add="+")
            card.bind("<Map>", self.schedule, add="+")
        grid.bind("<Configure>", self.schedule, add="+")
        self.schedule()

    def schedule(self, _event=None):
        if self.job is None and not self.scope.closed:
            self.job = self.scope.after_idle(self.align)

    def align(self):
        self.job = None
        grid = self.grid
        width = grid.winfo_width()
        if not grid.winfo_ismapped() or width <= 1:
            return
        plan = grid.planner.plan(width, [card.spec for card in self.cards.values()],
                                 grid.grid_spec)
        desired = dict.fromkeys(self.cards, 0)
        if plan.column_count == 3:
            for band in plan.bands:
                if len(band.lanes) < 2 or any(len(lane.cards) != 1 for lane in band.lanes):
                    continue
                keys = [lane.cards[0].key for lane in band.lanes]
                natural = {}
                for key in keys:
                    card = self.cards[key]
                    spacer = self.spacers[key]
                    extra = spacer.winfo_reqheight() if spacer.winfo_manager() else 0
                    natural[key] = card.inner.winfo_reqheight() + 2 * card.pad_y - extra
                tallest = max(natural.values())
                for key in keys:
                    desired[key] = max(0, tallest - natural[key])
        for key, extra in desired.items():
            spacer = self.spacers[key]
            card = self.cards[key]
            if str(spacer.cget("bg")) != card.fill_color:
                spacer.configure(bg=card.fill_color)
            if extra <= 0:
                if spacer.winfo_manager():
                    spacer.pack_forget()
                continue
            if spacer.winfo_pixels(str(spacer.cget("height"))) != extra:
                spacer.configure(height=extra)
            if not spacer.winfo_manager():
                spacer.pack(fill="x")


class ConnectedLearningWorkspace(ScrollPane):
    """Real local training overview backed by the existing learning aggregates."""

    def __init__(self, master, app):
        super().__init__(master, app.theme.window)
        self.app = app
        self._themed_labels = []
        self._themed_buttons = []
        self._card_actions = []
        self._cards = {}
        self._build()

    def _build(self):
        app = self.app
        context = bento_context(app, self)
        self._action_font = tkfont.Font(root=self, font=context.resolve_font(10))
        context = bento_context(app, self, button_font=self._action_font)
        self.context = context

        self.overview = workspace_card(self.content, app, "overview")
        self.overview.pack(fill="x", padx=WORKSPACE_MARGIN, pady=(0, WORKSPACE_MARGIN))
        header = self.header = self.overview.body
        eyebrow = tk.Label(
            header, text=app.t("learning.workspace.eyebrow"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9, "bold"),
        )
        _wrap_to_widget(eyebrow)
        eyebrow.pack(fill="x")
        title = tk.Label(
            header, text=app.t("learning.workspace.title"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_primary"),
            font=context.resolve_font(21, "bold"),
        )
        _wrap_to_widget(title)
        title.pack(fill="x", pady=(3, 0))
        intro = tk.Label(
            header, text=app.t("learning.workspace.intro"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(11),
            wraplength=760,
        )
        _wrap_to_widget(intro)
        intro.pack(fill="x", pady=(3, 0))
        self.header_labels = ((eyebrow, "learning.workspace.eyebrow", 9, "bold", "text_muted"),
                              (title, "learning.workspace.title", 21, "bold", "text_primary"),
                              (intro, "learning.workspace.intro", 11, "normal", "text_muted"))

        grid = BentoGrid(self.content, context)
        self._grid = grid
        grid.pack(fill="x", padx=WORKSPACE_MARGIN, pady=(0, WORKSPACE_MARGIN))
        card_specs = (
            ("continue", "learning.workspace.continue", "featured", 2, 2),
            ("progress", "learning.workspace.progress", "standard", 1, 2),
            ("due", "learning.workspace.due", "standard", 1, 2),
            ("personal", "learning.workspace.personal", "standard", 1, 2),
            ("activity", "learning.workspace.activity", "standard", 1, 2),
            ("explore", "learning.workspace.explore", "standard", 2, 4),
        )
        self._titles = {key: title_key for key, title_key, *_ in card_specs}
        for order, (key, title_key, variant, span, weight) in enumerate(card_specs):
            card = BentoCard(
                grid,
                context,
                spec=BentoCardSpec(key, title=app.t(title_key), variant=variant,
                                   span=span, order=order, weight=weight),
            )
            _wrap_to_widget(card.header._title_label)
            self._cards[key] = card
            grid.add_card(card)

        self.continue_label = self._label(self._cards["continue"].body, "learning.workspace.empty_chain")
        self.continue_button = self._button(
            self._cards["continue"].body, "learning.workspace.continue_action",
            self._continue_training, "accent",
        )

        progress_body = self._cards["progress"].body
        progress_row = tk.Frame(progress_body, bg=context.resolve_color("card_bg"))
        self.progress_row = progress_row
        progress_row.pack(fill="x")
        progress_row.columnconfigure((0, 1), weight=1, uniform="learning-progress")
        self.progress_solved = BentoMetric(progress_row, context, value="0",
                                           label=app.t("learning.workspace.solved"))
        self.progress_solved.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.progress_due = BentoMetric(progress_row, context, value="0",
                                        label=app.t("learning.workspace.due_count"))
        self.progress_due.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self._metrics = ((self.progress_solved, "learning.workspace.solved"),
                         (self.progress_due, "learning.workspace.due_count"))
        for metric, _ in self._metrics:
            _wrap_to_widget(metric._text_label)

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
        explore_actions = (
            ("learning.daily", lambda: app._create_learning_chain(ChainKind.MIXED)),
            ("learning.collection", app._open_personal_collection),
            ("learning.puzzle_lab", app.open_puzzle_lab),
            ("learning.endgames", app._open_endgame_lab),
            ("learning.openings", app._open_opening_lab),
        )
        self.explore_toolbar, self._layout_explore = _studio_actions(
            explore_body, context, [(app.t(key), callback, "neutral") for key, callback in explore_actions],
        )
        self.explore_buttons = self.explore_toolbar.buttons
        self.explore_toolbar.pack(fill="x")
        self._themed_buttons.extend(
            (button, key) for button, (key, _) in zip(self.explore_buttons, explore_actions, strict=True)
        )
        self.track_actions(self.explore_toolbar)

        activity_body = self._cards["activity"].body
        self.activity_label = self._label(activity_body, "learning.workspace.activity_empty")

        self._band_alignment = _WorkspaceBandAlignment(grid, self._cards)
        self.refresh()

    def _label(self, master, key):
        label = tk.Label(
            master, text=self.app.t(key), justify="left", anchor="w", wraplength=420,
            bg=self.context.resolve_color("card_bg"), fg=self.context.resolve_color("text_muted"),
            font=self.context.resolve_font(10),
        )
        _wrap_to_widget(label)
        label.pack(fill="x", pady=(0, 8))
        self._themed_labels.append((label, key))
        return label

    def _button(self, parent, key, callback, role="neutral"):
        button = self.app._button(parent, self.app.t(key), callback, role="new" if role == "accent" else "neutral")
        button.pack(fill="x", pady=(4, 0))

        def wrap(event):
            width = max(1, event.width - 28)
            if int(button.cget("wraplength")) != width:
                button.configure(wraplength=width, justify="left")

        button.bind("<Configure>", wrap, add="+")
        self.track_actions(button)
        self._card_actions.append((button, key))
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
        context = bento_context(self.app, self, button_font=self._action_font)
        self._action_font.config(**tkfont.Font(root=self, font=context.resolve_font(10)).actual())
        self.context = context
        self._grid.update_theme(context)
        self._band_alignment.schedule()
        self.explore_toolbar.configure(bg=context.resolve_color("card_bg"))
        self.overview.set_theme(context)
        card_bg = context.resolve_color("card_bg")
        self.progress_row.configure(bg=card_bg)
        for metric, _ in self._metrics:
            metric.configure(bg=card_bg)
            metric._value_label.master.configure(bg=card_bg)
            metric._value_label.configure(bg=card_bg, fg=context.resolve_color("text_primary"),
                                          font=context.resolve_font(context.tokens.font_size_headline, "bold"))
            metric._text_label.configure(bg=card_bg, fg=context.resolve_color("text_muted"),
                                         font=context.resolve_font(context.tokens.font_size_small))
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        for label, _key, size, weight, color in self.header_labels:
            label.configure(bg=context.resolve_color("card_bg"), fg=context.resolve_color(color),
                            font=context.resolve_font(size, weight))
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
        _retitle_cards(self._cards, self._titles, app.t)
        for metric, key in self._metrics:
            metric.label_str = app.t(key)
            metric._text_label.configure(text=metric.label_str)
        for label, key, *_ in self.header_labels:
            label.configure(text=app.t(key))
        for label, key in self._themed_labels:
            label.configure(text=app.t(key))
        for button, key in self._card_actions:
            button.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            _fit_studio_button(button, app.t(key), self._action_font)
        self._layout_explore()

        if app.db is None:
            self.due_button.configure(state=tk.DISABLED)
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
        self.due_button.configure(state=tk.NORMAL if due_count else tk.DISABLED)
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
        self.continue_button.configure(text=app.t("learning.workspace.continue_action" if chain_name else "learning.daily"))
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
                    status=app.t(f"learning.workspace.attempt.{latest.status.value}"),
                )
            )
        else:
            self.activity_label.configure(text=app.t("learning.workspace.activity_empty"))

    def on_show(self):
        self.refresh()


class StudyWorkspace(tk.Frame):
    """Integrated local study library and editor workspace."""

    SPLIT_MIN_WIDTH = 1060
    LIBRARY_WIDTH = 390

    def __init__(self, master, app):
        super().__init__(master, background=app.theme.window)
        self.app = app
        self._themed_labels = []
        self._themed_buttons = []
        self._studies = {}
        self._selected_study_id = None
        self.context = bento_context(app, self)
        self._editing = False
        self._split = None
        # The host allocates the viewport. The two scroll canvases request only
        # 1x1 and must not renegotiate that allocation on a split transition.
        self.grid_propagate(False)
        self.grid_rowconfigure(1, weight=1)
        self._build_library()
        self.editor_host = ScrollPane(self, app.theme.window)
        self.editor_host.canvas.configure(width=1, height=1)
        self.editor_card = workspace_card(self.editor_host.content, app, "study-editor", compact=True)
        self.editor_card.pack(fill="x", padx=WORKSPACE_MARGIN)
        self.return_to_library = self._button(self.editor_card.body, "study.workspace.back_to_library",
                                              self._show_library, "neutral")
        self.editor = None
        self._ensure_editor()
        self.bind("<Configure>", lambda event: self._layout(event.width), add="+")
        self._layout(self.winfo_width())
        self.refresh()

    def _layout(self, width):
        split = width >= self.SPLIT_MIN_WIDTH and self.editor is not None
        if split != self._split:
            self._split = split
            self._show_panes()

    def _show_panes(self):
        split_editor = self._split and self.editor.study is not None
        self.grid_columnconfigure(0, weight=0 if split_editor else 1,
                                  minsize=self.LIBRARY_WIDTH if split_editor else 0)
        self.grid_columnconfigure(1, weight=int(split_editor))
        if self._split or not self._editing:
            self.library_pane.grid(row=1, column=0, sticky="nsew")
        else:
            self.library_pane.grid_remove()
        if split_editor or self._editing:
            self.editor_host.grid(row=1, column=int(self._split), sticky="nsew")
        else:
            self.editor_host.grid_remove()
        if not self._split and self._editing:
            self.return_to_library.pack(before=self.editor.frame, anchor="w", pady=(0, 8))
        else:
            self.return_to_library.pack_forget()

    def _show_editor(self):
        self._editing = True
        self._show_panes()
        if not self._split:
            self.return_to_library.focus_set()

    def on_hide(self):
        if self.editor is not None:
            self.editor.suspend_load()

    def _show_library(self):
        if self.editor is not None:
            self.editor.suspend_load()
        self._editing = False
        self._show_panes()
        self.tree.focus_set()

    def _ensure_editor(self):
        if self.editor is None and self.app.db is not None:
            from .study_dialog import StudyDialog

            self.editor = StudyDialog(
                self.app, parent=self.editor_card.body, embedded=True, show_catalog=False,
                on_library_change=self._library_changed,
            )
            self.editor_host.track_actions(self.editor.frame)

    def _build_library(self):
        app = self.app
        self.library_pane = ScrollPane(self, app.theme.window)
        self.library_pane.canvas.configure(width=1, height=1)
        self.library_card = workspace_card(self.library_pane.content, app, "library", compact=True)
        self.library_card.pack(fill="x", padx=WORKSPACE_MARGIN)
        library = self.library_card.body
        library.columnconfigure(0, weight=1)
        library.rowconfigure(5, weight=1)
        library.bind("<Configure>", self._fit_library, add="+")
        self.eyebrow = self._label(library, "study.workspace.eyebrow", size=9, bold=True)
        self.eyebrow.grid(row=0, column=0, sticky="w")
        self.title = self._label(library, "study.workspace.title", size=21, bold=True, color="text_primary")
        self.title.grid(row=1, column=0, sticky="ew", pady=(2, 4))
        self.intro = self._label(library, "study.workspace.intro", size=10)
        self.intro.grid(row=2, column=0, sticky="ew", pady=(0, 8))

        toolbar = ttk.Frame(library, style="Glide.Paper.TFrame")
        toolbar.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 8))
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
            library, columns=columns, show="tree headings", height=5, selectmode="browse",
        )
        self.tree.heading("#0", text=app.t("study.workspace.name"))
        self.tree.column("#0", width=120, minwidth=65, stretch=True)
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

        self.detail = ttk.Label(library, style="Glide.Paper.TLabel", wraplength=240, justify="left")
        self.detail.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(8, 4))
        self.status = ttk.Label(library, style="Glide.Paper.TLabel", wraplength=240, justify="left")
        self.status.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        self.action_card = workspace_card(self.library_pane.content, app, "study-actions", compact=True)
        self.action_card.pack(fill="x", padx=WORKSPACE_MARGIN, pady=WORKSPACE_MARGIN)
        actions = self.action_card.body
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
        self.library_actions = []
        self._groups = []
        for title, items in (("study.group.library", entries[:7]), ("study.group.import", entries[7:11]),
                             ("study.group.tools", entries[11:])):
            heading = self._label(actions, title, size=11, bold=True, color="text_primary")
            heading.pack(fill="x", pady=(8 if self._groups else 0, 4))
            group = tk.Frame(actions, bg=self.context.resolve_color("card_bg"))
            group.pack(fill="x")
            buttons = [self._button(group, key, callback, role) for key, callback, role in items]
            self.library_actions.extend(buttons)
            self._groups.append((group, buttons))
        self._library_columns = None
        actions.bind("<Configure>", self._fit_library_actions, add="+")
        self.library_pane.track_actions(toolbar)
        self.library_pane.track_actions(actions)
        self.tree.bind("<FocusIn>", self.library_pane._reveal_focus, add="+")

    def _label(self, parent, key, *, size=10, bold=False, color="text_muted"):
        label = tk.Label(
            parent, text=self.app.t(key), anchor="w", justify="left",
            bg=self.context.resolve_color("card_bg"), fg=self.context.resolve_color(color),
            font=self.context.resolve_font(size, "bold" if bold else "normal"),
        )
        self._themed_labels.append((label, key, size, bold, color))
        return label

    def _fit_library(self, event):
        width = max(1, event.width - 36)
        for label in (self.eyebrow, self.title, self.intro, self.detail, self.status):
            label.configure(wraplength=width)

    def _fit_library_actions(self, event):
        self._layout_library_actions(event.width)

    def _layout_library_actions(self, width):
        longest = max(button.winfo_reqwidth() for button in self.library_actions)
        columns = max(1, min(4, width // (longest + 8)))
        if columns == self._library_columns:
            return
        self._library_columns = columns
        for group, buttons in self._groups:
            for column in range(4):
                group.columnconfigure(column, weight=int(column < columns),
                                      uniform="actions" if column < columns else "")
            for index, button in enumerate(buttons):
                row, column = divmod(index, columns)
                button.grid(row=row, column=column, sticky="ew", padx=(0, 4), pady=2)

    def _button(self, parent, key, callback, role):
        button = self.context.make_button(parent, self.app.t(key), callback, role)
        self._themed_buttons.append((button, key))
        return button

    def _selected(self):
        selected = self.tree.selection()
        return self._studies.get(selected[0]) if selected else None

    def _show_selection(self):
        study = self._selected()
        for index in (0, 2, 3, 4, 5, 6):
            self.library_actions[index].set_enabled(study is not None)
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

    def _open_selected(self, *, reveal=True):
        study = self._selected()
        if study is None or self.editor is None:
            return
        self._selected_study_id = study.study_id
        if not (reveal and self.editor.resume_load(study.study_id)):
            self.editor.open_study(study.study_id, origin="workspace")
        self._sync_navigation()
        if reveal:
            self._show_editor()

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
        self._show_editor()

    def _with_selected(self, action=None):
        self._open_selected(reveal=False)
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
        if self.editor is not None:
            self.editor.refresh_load_feedback()
        for label, key, _size, _bold, _color in self._themed_labels:
            label.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            button.set_text(app.t(key))
        actions = self.action_card.body
        self._library_columns = None
        self._layout_library_actions(actions.winfo_width())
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
        self.tree.grid_remove()
        self.tree_scroll.grid_remove()
        self._show_selection()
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
        if studies:
            self.tree.grid()
            self.tree_scroll.grid()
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
        for card in (self.editor_card, self.library_card, self.action_card):
            card.set_theme(self.context)
        for group, _buttons in self._groups:
            group.configure(bg=self.context.resolve_color("card_bg"))
        self.configure(bg=roles["bg"])
        for pane in (self.library_pane, self.editor_host):
            pane.configure(bg=roles["bg"])
            pane.canvas.configure(bg=roles["bg"])
            pane.content.configure(bg=roles["bg"])
        for label, _key, size, bold, color in self._themed_labels:
            label.configure(
                bg=self.context.resolve_color("card_bg"),
                fg=self.context.resolve_color(color),
                font=self.context.resolve_font(size, "bold" if bold else "normal"),
            )
        for button, _key in self._themed_buttons:
            button.set_theme(roles)
        if self.editor is not None:
            self.editor.board.set_theme(self.app.theme)
        scroll = self.tree.yview()
        self.refresh()
        if scroll:
            self.tree.yview_moveto(scroll[0])

    def relabel(self) -> None:
        if self.editor is not None:
            self.editor.relabel()

    def on_show(self):
        if self.editor is not None and (self._split or self._editing):
            self.editor.resume_load()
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

        self.overview = workspace_card(self.content, app, "overview")
        self.overview.pack(fill="x", padx=WORKSPACE_MARGIN, pady=(0, WORKSPACE_MARGIN))
        header = self.header = self.overview.body
        self.eyebrow = tk.Label(
            header, text=app.t("analysis.workspace.eyebrow"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9, "bold"),
        )
        _wrap_to_widget(self.eyebrow)
        self.eyebrow.pack(fill="x")
        self.title = tk.Label(
            header, text=app.t("analysis.workspace.title"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_primary"),
            font=context.resolve_font(21, "bold"),
        )
        _wrap_to_widget(self.title)
        self.title.pack(fill="x", pady=(3, 0))
        self.intro = tk.Label(
            header, text=app.t("analysis.workspace.intro"), anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(11),
            wraplength=760,
        )
        _wrap_to_widget(self.intro)
        self.intro.pack(fill="x", pady=(3, 0))
        self.source_context_label = tk.Label(
            header, text="", anchor="w", bg=context.resolve_color("card_bg"),
            fg=context.resolve_color("text_muted"), font=context.resolve_font(10),
        )
        _wrap_to_widget(self.source_context_label)
        self.source_context_label.pack(fill="x", pady=(4, 0))

        header_actions = (
            ("analysis.workspace.saved_game", self.open_saved_game, "primary"),
            ("analysis.archive", self.open_saved_analysis, "secondary"),
            ("analysis.workspace.current_game", self.open_current_game, "secondary"),
            ("analysis.position", self.analyze_loaded_position, "secondary"),
        )
        self._header_font = tkfont.Font(root=self, font=context.resolve_font(10))
        actions_context = bento_context(app, self, button_font=self._header_font)
        self.action_toolbar, self._layout_header_actions = _studio_actions(
            header, actions_context,
            [(app.t(key), callback, role) for key, callback, role in header_actions],
            background="card_bg",
        )
        buttons = self.action_toolbar.buttons
        self.saved_button, self.archive_button, self.current_button, self.position_button = buttons
        self._header_actions = tuple(zip(buttons, (key for key, _, _ in header_actions), strict=True))
        self.action_toolbar.pack(fill="x", pady=(10, 0))
        self.track_actions(self.action_toolbar)

        grid = BentoGrid(self.content, context)
        self._grid = grid
        grid.pack(fill="x", padx=WORKSPACE_MARGIN, pady=(0, WORKSPACE_MARGIN))
        specs = (
            ("board", "analysis.workspace.board", "featured", 2, 4),
            ("inspector", "analysis.workspace.inspector", "standard", 1, 2),
            ("graph", "analysis.workspace.graph", "standard", 2, 4),
            ("coach", "coach.inspector.title", "standard", 1, 2),
        )
        self.cards = {}
        self._titles = {key: title_key for key, title_key, *_ in specs}
        for order, (key, title_key, variant, span, weight) in enumerate(specs):
            card = BentoCard(
                grid, context,
                spec=BentoCardSpec(
                    key, title=app.t(title_key), variant=variant,
                    span=span, order=order, weight=weight,
                ),
            )
            _wrap_to_widget(card.header._title_label)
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
        self.board.configure(width=1, height=340)
        self.board.bind("<Configure>", self._fit_analysis_board, add="+")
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
        self.empty_hint = tk.Label(board_body, anchor="w", bg=context.resolve_color("card_bg"),
                                   fg=context.resolve_color("text_muted"), font=context.resolve_font(11))
        _wrap_to_widget(self.empty_hint)
        self._game_panes = board_frame, move_frame
        self.preview = BoardPreview(board_body, app, size=228)

        inspector = self.cards["inspector"].body
        self.engine_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_engine"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        _wrap_to_widget(self.engine_label)
        self.engine_label.pack(fill="x", pady=(0, 8))
        self.moment_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_moments"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        _wrap_to_widget(self.moment_label)
        self.moment_label.pack(fill="x", pady=(0, 8))
        self.variant_label = tk.Label(
            inspector, text=app.t("analysis.workspace.no_variants"),
            justify="left", anchor="w", wraplength=420,
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(10),
        )
        _wrap_to_widget(self.variant_label)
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
        coach = self.cards["coach"].body
        self.coach_status = tk.Label(
            coach, text=app.t("coach.inspector.idle"), anchor="w", justify="left",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=context.resolve_font(9), wraplength=420,
        )
        _wrap_to_widget(self.coach_status)
        self.coach_status.pack(fill="x", pady=(0, 6))
        coach_actions = ttk.Frame(coach, style="Glide.Paper.TFrame")
        coach_actions.pack(fill="x", pady=(0, 6))
        self.coach_explain_button = context.make_button(
            coach_actions, app.t("coach.inspector.explain"), self._start_coach_explanation, "accent",
        )
        self.coach_explain_button.pack(fill="x", pady=(0, 6))
        self.coach_settings_button = context.make_button(
            coach_actions, app.t("coach.inspector.settings"), app._open_coach_setup, "neutral",
        )
        self.coach_settings_button.pack(fill="x")
        coach_output_frame = ttk.Frame(coach, style="Glide.Paper.TFrame")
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
        _wrap_to_widget(self.graph_status)
        self.graph_status.pack(fill="x", pady=(0, 8))
        self.graph = LineChart(
            graph_body, [series("evaluation", app.t("analysis.workspace.evaluation"), [], unit="cp")],
            context=context, height=190, on_select=self._select_graph_point,
        )
        self.graph.pack(fill="x")
        for widget in (self.first_button, self.previous_button, self.next_button,
                       self.original_button, self.train_button, self.coach_explain_button,
                       self.coach_settings_button):
            self.track_actions(widget)
        for widget in (self.board, self.move_list, self.variant_choice, self.coach_output):
            widget.bind("<FocusIn>", self._reveal_focus, add="+")
        self._band_alignment = _WorkspaceBandAlignment(grid, self.cards)
        self.refresh()

    def set_theme(self, roles):
        context = bento_context(self.app, self)
        self.context = context
        self._grid.update_theme(context)
        self._band_alignment.schedule()
        self._header_font.config(**tkfont.Font(root=self, font=context.resolve_font(10)).actual())
        self.overview.set_theme(context)
        canvas_bg = context.resolve_color("card_bg")
        for button, _ in self._header_actions:
            button.set_theme(dict(roles, card=canvas_bg))
        self.action_toolbar.configure(bg=canvas_bg)
        for label, size, weight, color in (
            (self.eyebrow, 9, "bold", "text_muted"),
            (self.title, 21, "bold", "text_primary"),
            (self.intro, 11, "normal", "text_muted"),
        ):
            label.configure(bg=canvas_bg, fg=context.resolve_color(color), font=context.resolve_font(size, weight))
        for label in (self.move_label, self.engine_label, self.moment_label, self.variant_label,
                      self.coach_status, self.graph_status):
            label.configure(bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"))
        self.move_label.master.configure(bg=context.resolve_color("card_bg"))
        self.board.master.configure(bg=context.resolve_color("card_bg"))
        self.move_list.configure(
            background=self.app.theme.paper, foreground=self.app.theme.ink,
            selectbackground=self.app.theme.selection, selectforeground=self.app.theme.selection_text,
            highlightbackground=self.app.theme.line, font=context.resolve_font(10),
        )
        for button in (self.first_button, self.previous_button, self.next_button, self.original_button,
                       self.train_button, self.coach_explain_button, self.coach_settings_button):
            button.set_theme(roles)
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        self.board.set_theme(self.app.theme)
        self.source_context_label.configure(
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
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

    def relabel(self) -> None:
        self.board.t = self.app.t
        if self.game is None or not self.move_list.size():
            self._set_coach_output(self.app.t("coach.inspector.empty"))
            return
        selection = self.move_list.curselection()
        scroll = self.move_list.yview()
        self.move_list.delete(0)
        self.move_list.insert(0, self.app.t("replay.start"))
        for index in selection:
            self.move_list.selection_set(index)
        self.move_list.yview_moveto(scroll[0])

    def refresh(self):
        app = self.app
        self.eyebrow.configure(text=app.t("analysis.workspace.eyebrow"))
        self.title.configure(text=app.t("analysis.workspace.title"))
        self.intro.configure(text=app.t("analysis.workspace.intro"))
        _retitle_cards(self.cards, self._titles, app.t)
        for button, key in self._header_actions:
            _fit_studio_button(button, app.t(key), self._header_font)
        self._layout_header_actions()
        self.move_label.configure(text=app.t("analysis.workspace.moves"))
        self.first_button.set_text(app.t("replay.start"))
        self.previous_button.set_text(app.t("replay.previous"))
        self.next_button.set_text(app.t("replay.next"))
        self.train_button.set_text(app.t("analysis.workspace.save_training"))
        if self.study_context is not None:
            self.source_context_label.configure(
                text=app.t("analysis.workspace.study_source", study=self.study_context["study_title"]),
            )
        self.original_button.set_text(app.t("analysis.workspace.original_position"))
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
            self.source_context_label.configure(text=app.t("analysis.workspace.no_saved_games"))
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
        self.empty_hint.grid_remove()
        self.preview.grid_remove()
        for button in (self.train_button, self.original_button, self.coach_explain_button):
            button.set_enabled(True)
        self.variant_choice.configure(state="readonly")
        for pane in self._game_panes:
            pane.grid()
        self.first_button.configure(state="normal")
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
            self.set_game(self.app.game)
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

    def _fit_analysis_board(self, event):
        height = max(220, min(480, event.width))
        if int(self.board["height"]) != height:
            self.board.configure(height=height)

    def _refresh_empty_position(self):
        app = self.app
        if self.progress is None:
            self.engine_label.configure(text=app.t("analysis.workspace.no_engine"))
            self.moment_label.configure(text=app.t("analysis.workspace.no_moments"))
            self.variant_label.configure(text=app.t("analysis.workspace.no_variants"))
            self.graph_status.configure(text=app.t("analysis.workspace.graph_empty"))
        if self.game is None:
            for pane in self._game_panes:
                pane.grid_remove()
            self.empty_hint.configure(text=app.t("analysis.workspace.choose"),
                                      bg=self.context.resolve_color("card_bg"),
                                      fg=self.context.resolve_color("text_muted"),
                                      font=self.context.resolve_font(11))
            self.empty_hint.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.preview.configure(bg=self.context.resolve_color("card_bg"))
            self.preview.set_position(app.game.state, self.empty_hint.cget("text"))
            self.preview.grid(row=1, column=0, columnspan=2, pady=(8, 0))
            for button in (self.train_button, self.original_button, self.coach_explain_button):
                button.set_enabled(False)
            self.variant_choice.configure(state="disabled")
            self.first_button.configure(state="disabled")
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


def software_view(app, *, modal=True, system=False, opener=None, on_close=None):
    from .. import __version__
    from .branding import about_icon_image

    link_opener = opener or open_new_tab

    t = app.t
    dialog = modal_session.create_dialog(app.root, t("about.title" if system else "home.software"),
                                         background=app.theme.window, transient=True)
    remembered = modal_session.remember_focus(app.root, dialog, app.board)
    context = bento_context(app, dialog)
    catalog = software_catalog.load_ecosystem()
    family_logos = CatalogLogoProvider(dialog, catalog=catalog, size=80)

    def product_logo(product):
        if product.id == "chess-and-chains":
            return about_icon_image(dialog)
        return family_logos(product)

    max_width, max_height = dialog.maxsize()
    width, height = min(980, max_width), min(780, max_height)
    dialog.minsize(min(560, width), min(480, height))
    place_dialog(dialog, app.root, (width, height))
    margin = context.tokens.grid_margin
    close = context.make_button(dialog, t("button.close"), dialog.destroy, "neutral")
    close.pack(side="bottom", anchor="e", padx=margin, pady=(0, margin))
    pane = ScrollPane(dialog, app.theme.window, gutter=False)
    pane.pack(fill="both", expand=True)
    texts = default_texts(t.locale)
    texts["links"].update({
        "repository": t("about.source_code"),
        "website": t("about.website"),
    })
    app_info = AppInfo(
        product_id="chess-and-chains",
        name="Chess & Chains",
        version=__version__,
        status="development",
    )
    about_view = ProductAboutView(
        pane.content,
        context,
        catalog,
        current_id="chess-and-chains",
        app_info=app_info,
        language=t.locale,
        tagline=t("about.body"),
        description=t("about.body"),
        credits=(t("about.credit_code"), t("about.credit_design")),
        extra_links=(
            (t("about.github"), "https://github.com/n05a-design"),
            (t("about.website"), "https://shaye.de/"),
            (t("about.instagram"), "https://www.instagram.com/off.shaye/"),
            (t("about.license_notices"), "https://github.com/n05a-design/chess-and-chains/blob/main/THIRD_PARTY_NOTICES.md"),
        ),
        license_text=t("about.code_license"),
        on_link=link_opener,
        logo_provider=product_logo,
        hero_logo_size=96,
        card_logo_size=80,
        texts=texts,
        include_current_in_family=False,
    )
    about_view.pack(
        fill="both",
        expand=True,
        padx=context.tokens.grid_margin,
        pady=context.tokens.grid_margin,
    )
    pane.track_actions(about_view)
    dialog.about_view = about_view
    dialog.portfolio = about_view.family_view
    dialog._about_emblem = about_view.hero_logo_image or about_icon_image(dialog)

    def finish(_event=None):
        if callable(on_close):
            on_close()
        if not getattr(dialog, modal_session.ACTIVE_ATTRIBUTE, False):
            modal_session.return_focus(app.root, dialog, remembered)
        try:
            dialog.destroy()
        except tk.TclError:
            pass
        return "break"

    close.command = finish
    dialog.bind("<Escape>", finish)
    dialog.protocol("WM_DELETE_WINDOW", finish)
    modal_session.bring_to_front(dialog)
    close.focus_set() if system else pane.canvas.focus_set()
    if modal:
        modal_session.wait_modal(app.root, dialog, parent=app.root if system else None)
    return dialog


def component_gallery(app):
    """Render the canonical showcase factories inside the application's Tk root."""
    t = app.t
    dialog = modal_session.create_dialog(app.root, t("home.gallery"), background=app.theme.window,
                                         transient=True)
    place_dialog(dialog, app.root, (900, 650))
    context = bento_context(app, dialog)
    environment = ShowcaseEnv(dict(context.theme), context.resolve_font, {"bento_context": context})
    registry = ShowcaseRegistry(shell_entries()).extend(bento_entries())
    entries = [entry for entry in registry.entries() if entry.build is not None]
    picker = ttk.Combobox(dialog, values=[f"{entry.framework} · {entry.name}" for entry in entries],
                          state="readonly")
    picker.pack(fill="x", padx=12, pady=12)
    close = context.make_button(dialog, t("button.close"), dialog.destroy, "neutral")
    close.pack(side="bottom", anchor="e", padx=12, pady=8)
    pane = ScrollPane(dialog, app.theme.window, gutter=False)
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


def __getattr__(name):
    """Keep ``glide_views.ChessHome`` importable; the start page lives in ``home.py`` (V0.5.0)."""
    if name == "ChessHome":
        from .home import ChessHome

        return ChessHome
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
