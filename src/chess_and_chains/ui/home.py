"""Chess & Chains start page on Glide Bento (ChessHome).

SPDX-License-Identifier: MPL-2.0

Moved out of ``glide_views.py`` for V0.5.0 (package C3) so dashboard work does
not collide with the play, study and analysis views. Reading order:
continue -> new today -> keep going -> find again -> discover. All numbers
come from local data through ``application.home_dashboard``; this module only
lays them out.
"""
from __future__ import annotations

from datetime import datetime
import sqlite3
import tkinter as tk
from tkinter import font as tkfont

from glide_bento.card import BentoCard
from glide_bento.charts import ProgressBar
from glide_bento.components import BentoMetric
from glide_bento.grid import BentoGrid
from glide_bento.marketing import CatalogLogoProvider
from glide_bento.specs import BentoCardSpec
from glide_shell import modal_session, software_catalog
from glide_shell.controls import SIZES

from ..application.commands import CommandContext, CommandId, CommandStatus
from ..application.daily_puzzle import DailyPuzzleState, daily_puzzle, local_day
from ..application.home_dashboard import (
    CALENDAR_WEEKS,
    CatalogueState,
    EngineState,
    RecentKind,
    StationState,
    activity_calendar,
    chain_route,
    classify_catalogue,
    classify_engine,
    intensity,
    parse_timestamp,
    recent_entries,
    resume_summary,
)
from ..application.library import LibraryKind
from ..application.viewmodels import build_dashboard_view
from ..chess import ChessError, Color
from ..engines.bot import EngineConfigError
from ..puzzles.catalog import IndexedPuzzlePack
from ..puzzles.pack import DEMO_PACK_ID
from ..puzzles.training import ChainKind
from ..resources.provisioning import BUNDLED_ORIGIN
from ..storage import StorageError
from . import branding
from .glide_views import WORKSPACE_MARGIN, BoardPreview, ScrollPane, bento_context
from .theme import font_spec

# Reading order: continue -> new today -> keep going -> find again -> discover.
HOME_CARDS = (
    ("play", "home.hero.title", "featured", 2, 4),
    ("daily_puzzle", "home.daily.title", "featured", 1, 4),
    ("training", "home.training.title", "standard", 1, 3),
    ("progress", "home.progress.title", "standard", 1, 3),
    ("device", "home.device.title", "standard", 1, 3),
    ("library", "home.recent.title", "standard", 2, 3),
    ("analysis", "home.analysis", "standard", 1, 3),
    ("openings", "opening.menu", "compact", 1, 1),
    ("endgames", "endgame.menu", "compact", 1, 1),
    ("ecosystem", "home.software", "compact", 1, 1),
)
NARROW_HEADER = 520
ECOSYSTEM_LOGO_SIZE = 28
PROGRESS_METRICS = ("home.progress.games", "home.progress.solved", "home.progress.clean")


def _blend(front: str, back: str, amount: float) -> str:
    """Mix two #rrggbb colours; used for the calendar steps on every theme."""
    f = [int(front[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(back[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(b[c] + (f[c] - b[c]) * amount):02x}" for c in range(3))


class ChainRoute(tk.Canvas):
    """Atlas route of the active training chain, in the Puzzle Lab's station language."""

    def __init__(self, master, theme):
        self._theme = theme
        super().__init__(master, height=58, width=1, background=theme.paper, highlightthickness=0, takefocus=0)
        self.route = None
        self.bind("<Configure>", self._draw, add="+")

    def set_theme(self, theme):
        self._theme = theme
        self.configure(background=theme.paper)
        self._draw()

    def set_route(self, route):
        self.route = route
        self._draw()

    def _draw(self, _event=None):
        self.delete("all")
        width = self.winfo_width()
        if self.route is None or not self.route.stations or width < 45:
            return
        t = self._theme
        stations = self.route.stations
        step = (width - 24) / len(stations)
        points = [(12 + (offset + .5) * step, 16 + 12 * (offset % 2)) for offset in range(len(stations))]
        for (left, top), (right, bottom) in zip(points, points[1:]):
            middle = (left + right) / 2
            self.create_line(left, top, middle, top, middle, bottom, right, bottom,
                             fill=t.atlas_line, width=2, joinstyle=tk.ROUND)
        for (x, y), station in zip(points, stations):
            state = station.state
            if station.current:
                self.create_oval(x - 12, y - 12, x + 12, y + 12, outline=t.focus_ink, width=2,
                                 tags=("route-current",))
            marker = (t.brand_blue if state is StationState.SOLVED else
                      t.brand_red if state is StationState.REVEALED else t.ink)
            fill = t.brand_blue if state is StationState.SOLVED else t.paper
            self.create_oval(x - 8, y - 8, x + 8, y + 8, fill=fill, outline=marker, width=2,
                             tags=(f"route-{state.value}",))
            if state is StationState.SOLVED:
                self.create_line(x - 4, y, x - 1, y + 3, x + 4, y - 3, fill=t.selection_text, width=2)
            elif state is StationState.REVEALED:
                self.create_line(x - 3, y - 3, x + 3, y + 3, fill=t.brand_red, width=2)
                self.create_line(x - 3, y + 3, x + 3, y - 3, fill=t.brand_red, width=2)
            elif state is StationState.SKIPPED:
                self.create_line(x - 4, y, x + 4, y, fill=t.ink, width=2)
            self.create_text(x, 49, text=str(station.number), fill=t.ink, font=("TkFixedFont", 9))


class ActivityHeatmap(tk.Canvas):
    """Twelve Monday-first weeks of real local activity; empty days stay visible."""

    CELL = 11
    GAP = 3

    def __init__(self, master, theme):
        self._theme = theme
        height = 7 * (self.CELL + self.GAP)
        super().__init__(master, height=height, width=1, background=theme.paper, highlightthickness=0, takefocus=0)
        self.calendar = None
        self.bind("<Configure>", self._draw, add="+")

    def set_theme(self, theme):
        self._theme = theme
        self.configure(background=theme.paper)
        self._draw()

    def set_calendar(self, calendar):
        self.calendar = calendar
        self._draw()

    def _colors(self):
        t = self._theme
        empty = t.line
        return (empty, _blend(t.brand_blue, t.paper, 0.35), _blend(t.brand_blue, t.paper, 0.65), t.brand_blue)

    def _draw(self, _event=None):
        self.delete("all")
        if self.calendar is None:
            return
        width = self.winfo_width()
        weeks = self.calendar.weeks
        pitch = self.CELL + self.GAP
        visible = max(1, min(len(weeks), (width + self.GAP) // pitch))
        colors = self._colors()
        for column, week in enumerate(weeks[-visible:]):
            for row, day in enumerate(week):
                if day is None:
                    continue
                x0, y0 = column * pitch, row * pitch
                level = intensity(day.total)
                self.create_rectangle(x0, y0, x0 + self.CELL, y0 + self.CELL, fill=colors[level],
                                      outline="", tags=(f"day-{level}",))
                if day.day == self.calendar.today:
                    self.create_rectangle(x0, y0, x0 + self.CELL, y0 + self.CELL,
                                          outline=self._theme.focus_ink, width=1, tags=("today",))


class ChessHome(ScrollPane):
    def __init__(self, master, app):
        super().__init__(master, app.theme.window)
        self.app = app
        self.dashboard = None
        self.dashboard_view = None
        self.recent = ()
        self.route = None
        self.calendar = None
        self.engine_state = EngineState.MISSING
        self.catalogue_state = CatalogueState.MISSING
        self._daily_pack = None
        self._button_font = tkfont.Font(root=self, font=self._button_font_spec())
        self._build()

    def _button_font_spec(self):
        return font_spec(10, scale_choice=self.app.settings.font_scale_choice,
                         weight_choice=self.app.settings.font_weight_choice)

    def set_theme(self, roles):
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        self._button_font.config(**tkfont.Font(root=self, font=self._button_font_spec()).actual())
        context = bento_context(self.app, self, button_font=self._button_font)
        self._theme_context = context
        self.dashboard.update_theme(context)
        self._apply_theme(context, roles)
        self._update_text()
        self.refresh()

    # ----- construction ---------------------------------------------------------
    def _build(self):
        app = self.app
        context = bento_context(app, self, button_font=self._button_font)
        self._theme_context = context
        self._themed_labels = []
        self._themed_frames = []
        self._themed_buttons = []
        self._cards = {}
        self._card_title_keys = {}
        self._locale = app.t.locale

        self.dashboard = BentoGrid(self.content, context)
        self.dashboard.pack(fill="x", padx=WORKSPACE_MARGIN, pady=(0, WORKSPACE_MARGIN))
        self.training_progress = None
        self.training_empty = None
        self.progress_empty = None
        self.metrics = []

        for order, (key, title_key, variant, span, weight) in enumerate(HOME_CARDS):
            spec = BentoCardSpec(key, title=app.t(title_key), variant=variant, span=span, order=order, weight=weight)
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
        self._build_endgames_card(context)
        self._build_progress_card(context)
        self._build_ecosystem_card(context)
        self._build_band_alignment()
        for card in self._cards.values():
            self.track_actions(card)
        self._apply_theme(context, context.theme)
        self._update_text()

    def _build_band_alignment(self):
        """Align single-card lanes only in the three-column dashboard.

        The shared Bento planner remains authoritative. Natural heights and
        responsive fallback stay intact; spacers are local to the dashboard.
        """
        self._band_job = None
        self._band_spacers = {}
        for key, card in self._cards.items():
            # Keep the daily action and its footer together at the bottom.
            parent = card.body if key == "daily_puzzle" else card.inner
            spacer = self._frame(parent)
            spacer.configure(height=1, bd=0, highlightthickness=0, takefocus=0)
            self._band_spacers[key] = spacer
            card.inner.bind("<Configure>", self._schedule_band_alignment, add="+")
            card.bind("<Map>", self._schedule_band_alignment, add="+")
        self.dashboard.bind("<Configure>", self._schedule_band_alignment, add="+")
        self._schedule_band_alignment()

    def _schedule_band_alignment(self, _event=None):
        if self._band_job is None:
            scope = self._theme_context.after_scope
            if scope is not None and not scope.closed:
                self._band_job = scope.after_idle(self._align_dashboard_bands)

    def _align_dashboard_bands(self):
        self._band_job = None
        width = self.dashboard.winfo_width()
        if not self.dashboard.winfo_ismapped() or width <= 1:
            return
        plan = self.dashboard.planner.plan(width, [c.spec for c in self._cards.values()],
                                           self.dashboard.grid_spec)
        desired = dict.fromkeys(self._cards, 0)
        if plan.column_count == 3:
            for band in plan.bands:
                if len(band.lanes) < 2 or any(len(lane.cards) != 1 for lane in band.lanes):
                    continue
                keys = [lane.cards[0].key for lane in band.lanes]
                natural = {}
                for key in keys:
                    card = self._cards[key]
                    spacer = self._band_spacers[key]
                    height = spacer.winfo_reqheight() if spacer.winfo_manager() else 0
                    natural[key] = card.inner.winfo_reqheight() + 2 * card.pad_y - height
                tallest = max(natural.values())
                for key in keys:
                    desired[key] = max(0, tallest - natural[key])
        for key, extra in desired.items():
            spacer = self._band_spacers[key]
            if extra <= 0:
                if spacer.winfo_manager():
                    spacer.pack_forget()
                continue
            if spacer.winfo_pixels(str(spacer.cget("height"))) != extra:
                spacer.configure(height=extra)
            if not spacer.winfo_manager():
                if key == "daily_puzzle":
                    anchor = self.daily_action if self.daily_action.winfo_manager() else self.daily_footer
                    spacer.pack(fill="x", before=anchor)
                else:
                    spacer.pack(fill="x")

    def _label(self, master, key, color_role, size, emphasis="normal", bg_role="card_bg"):
        label = tk.Label(
            master, text=self.app.t(key), justify="left", anchor="w", wraplength=560,
            bg=self._theme_context.resolve_color(bg_role),
            fg=self._theme_context.resolve_color(color_role),
            font=self._theme_context.resolve_font(size, emphasis),
        )
        self._themed_labels.append((label, key, color_role, size, emphasis, bg_role))
        label.bind("<Configure>", self._fit_wrap, add="+")
        return label

    def _plain(self, master, color_role, size, emphasis="normal", *, font=None):
        """A label whose text is data (no catalogue key), themed with the cards."""
        label = tk.Label(
            master, text="", justify="left", anchor="w", wraplength=320,
            bg=self._theme_context.resolve_color("card_bg"),
            fg=self._theme_context.resolve_color(color_role),
            font=font or self._theme_context.resolve_font(size, emphasis),
        )
        self._themed_labels.append((label, None, color_role, size, emphasis, "card_bg"))
        label.bind("<Configure>", self._fit_wrap, add="+")
        return label

    def _frame(self, master, role="card_bg"):
        frame = tk.Frame(master, bg=self._theme_context.resolve_color(role))
        self._themed_frames.append((frame, role))
        return frame

    @staticmethod
    def _fit_wrap(event):
        """Wrap copy at the width the layout actually grants (B11), cards and header alike."""
        inset = sum(event.widget.winfo_pixels(str(event.widget.cget(key)))
                    for key in ("padx", "borderwidth", "highlightthickness"))
        width = max(1, event.width - 2 * inset)
        current = event.widget.winfo_pixels(str(event.widget.cget("wraplength")))
        # Keep a conservative wrap when geometry rounds up by a pixel.
        # Always shrink to the available text area.
        if current > width or width - current > 2:
            event.widget.configure(wraplength=width)

    def _fit_header(self, event):
        """Keep the headline whole in narrow windows instead of clipping it (B11, B15)."""
        size = 22 if event.width < NARROW_HEADER else 34
        if size != self._headline_size:
            self._headline_size = size
            self.headline.configure(font=self._theme_context.resolve_font(size, "bold"))
            self._themed_labels = [
                (label, key, role, size if label is self.headline else old, emphasis, bg)
                for label, key, role, old, emphasis, bg in self._themed_labels
            ]
        self._render_headline(max_width=max(120, event.width - 4))

    def _render_headline(self, *, max_width: int | None = None):
        """Render the Rubik 700 display headline (UI01 E1 revision).

        Keeps ``text=app.t("home.headline")`` on the label for assistive
        technologies and falls back cleanly to system text if rasterisation fails.
        """
        app = self.app
        locale = app.t.locale
        color = app.theme.view_title
        self.headline.configure(fg=color)
        resolved_font = self._theme_context.resolve_font(self._headline_size, "bold")
        scaled_pts = abs(int(resolved_font[1])) if len(resolved_font) > 1 else self._headline_size
        target_height = max(16, min(96, round(scaled_pts * 1.35)))
        if max_width is None:
            header_width = self.headline.winfo_width()
            if header_width > 40:
                max_width = max(120, header_width - 4)
        clamped_height = target_height
        if max_width is not None:
            aspect = branding.headline_aspect(locale)
            if clamped_height * aspect > max_width:
                clamped_height = max(14, int(max_width / aspect))
        render_key = (locale, clamped_height, color)
        if render_key == self._headline_render_key and self._headline_photo is not None:
            return
        try:
            photo = branding.home_headline_photo(self.headline, locale, clamped_height, color)
        except (tk.TclError, ValueError, OSError):
            self._headline_photo = None
            self._headline_render_key = None
            self.headline.configure(image="", text=app.t("home.headline"))
            return
        self._headline_photo = photo
        self._headline_render_key = render_key
        self.headline.configure(image=photo, text=app.t("home.headline"))

    def _button(self, parent, key, callback, role="neutral"):
        button = self._theme_context.make_button(parent, self.app.t(key), callback, role)
        self._themed_buttons.append((button, key))
        return button

    # ----- 1 · continue -----------------------------------------------------------
    def _build_play_card(self, context):
        app = self.app
        card = self._cards["play"]
        self.header = self._frame(card.body)
        self.header.pack(fill="x", pady=(0, context.tokens.gap_default))
        self.eyebrow = self._label(self.header, "home.eyebrow", "text_muted", 9, "bold", "card_bg")
        self.eyebrow.pack(anchor="w", fill="x")
        # The brand headline leads the hero. The semantic Bento title stays
        # intact immediately beneath it; both remain inside the card.
        self.headline = self._label(card.inner, "home.headline", "text_primary", 34, "bold", "card_bg")
        self.headline.pack(anchor="w", fill="x", before=card.header,
                           pady=(0, context.tokens.gap_compact))
        self.intro = self._label(self.header, "home.intro", "text_muted", 11, "normal", "card_bg")
        self.intro.pack(anchor="w", fill="x", pady=(3, 0))
        self.trust = tk.Label(
            self.header, text="", justify="left", anchor="w",
            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
            font=("TkFixedFont", 9),
        )
        self.trust.pack(anchor="w", fill="x", pady=(context.tokens.gap_compact, 0))
        self.trust.bind("<Configure>", self._fit_wrap, add="+")
        self._headline_size = 34
        self._headline_photo = None
        self._headline_render_key = None
        self._render_headline()
        self.headline.bind("<Configure>", self._fit_header, add="+")

        row = self._frame(card.body)
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        copy = self._frame(row)
        copy.grid(row=0, column=0, sticky="nsew")
        self.hero_meta = self._plain(copy, "text_primary", 10, "bold")
        self.action_row = self._frame(copy)
        self.action_row.pack(fill="x", pady=(0, 8))
        self.primary_action = self._button(self.action_row, "home.hero.start_bot", app.open_home_bot_game, "accent")
        self.primary_action.pack(side="left", padx=(0, 8))
        self.local_action = self._button(self.action_row, "home.hero.local_game", app.open_home_local_game)
        self.local_action.pack(side="left")
        self.secondary_row = self._frame(copy)
        self.secondary_row.pack(fill="x")
        self.open_board = self._button(self.secondary_row, "home.open_board", app.open_home_game)
        self.open_board.pack(side="left", padx=(0, 8))
        self.level_action = self._button(self.secondary_row, "home.hero.bot_level", self._open_bot_level)
        self.level_action.pack(side="left")

        # Decoration belongs to the card surface, not its padded content row.
        self._mascot_color = app.theme.view_title
        self._mascot_dark = app.theme.is_dark
        self._mascot_photos = {size: branding.dashboard_mascot_photo(
            card, size, color=self._mascot_color, dark=self._mascot_dark)
            for size in branding.DASHBOARD_MASCOT_SIZES}
        self._mascot_photo = self._mascot_photos[max(branding.DASHBOARD_MASCOT_SIZES)]
        self.hero_mascot = tk.Label(card, image=self._mascot_photo,
                                    bg=context.resolve_color("card_bg"),
                                    bd=0, highlightthickness=0, padx=0, pady=0, takefocus=0)
        self._hero_body = card.body
        self._hero_row = row
        self._hero_stacked = None
        self._hero_mascot_visible = False
        self._hero_reserve = None
        self._hero_inset = None
        self._hero_min_height = None
        card.body.bind("<Configure>", lambda event: self._layout_hero(event.width), add="+")
        self.header.bind("<Configure>", lambda _event: self._layout_hero(card.body.winfo_width()), add="+")

    def _layout_hero(self, width):
        # The available width comes from the full body, never the reduced row.
        card = self._cards["play"]
        gap = self._theme_context.tokens.gap_default
        inset = max(card.pad_x, card.radius + 2)
        artwork_gap = gap + max(0, inset - card.pad_x)
        action_width = max(
            first.winfo_reqwidth() + second.winfo_reqwidth() + 8
            for first, second in (
                (self.primary_action, self.local_action),
                (self.open_board, self.level_action),
            )
        )
        # Preserve legible text and every real action at small widths or large fonts.
        # Prefer the large artwork; fall back to the smaller 130% variant.
        size = next((candidate for candidate in reversed(branding.DASHBOARD_MASCOT_SIZES)
                     if width >= candidate + artwork_gap + max(340, action_width)), 0)
        show_mascot = size > 0
        right_pad = size + artwork_gap if show_mascot else 0
        if show_mascot and self._mascot_photo is not self._mascot_photos[size]:
            self._mascot_photo = self._mascot_photos[size]
            self.hero_mascot.configure(image=self._mascot_photo)
        narrow = width < 560 or width - right_pad < action_width
        if self._hero_reserve != right_pad:
            self._hero_reserve = right_pad
            card.header.pack_configure(padx=(0, right_pad))
            self.header.pack_configure(padx=(0, right_pad))
            self._hero_row.pack_configure(padx=(0, right_pad))
        # Reserve enough total height for the artwork without a separate board row.
        # The headline is now full width: reserve artwork height BELOW it.
        upper_height = card.header.winfo_reqheight() + self.header.winfo_reqheight()
        minimum = max(0, size - upper_height + gap) if show_mascot else 0
        if self._hero_min_height != minimum:
            self._hero_min_height = minimum
            self._hero_row.rowconfigure(0, minsize=minimum)
        if show_mascot:
            if not self._hero_mascot_visible or self._hero_inset != inset:
                # One pixel preserves the card outline; no content padding below artwork.
                self.hero_mascot.place(relx=1.0, rely=1.0, x=-inset, y=-1, anchor="se")
                self.hero_mascot.lift()
        elif self._hero_mascot_visible:
            self.hero_mascot.place_forget()
        self._hero_mascot_visible = show_mascot
        self._hero_inset = inset
        if self._hero_stacked == narrow:
            return
        self._hero_stacked = narrow
        for first, second in (
            (self.primary_action, self.local_action),
            (self.open_board, self.level_action),
        ):
            if narrow:
                first.pack_configure(side="top", fill="x", padx=0, pady=(0, 6))
                second.pack_configure(side="top", fill="x")
            else:
                first.pack_configure(side="left", fill="none", padx=(0, 8), pady=0)
                second.pack_configure(side="left", fill="none")

    def _open_bot_level(self):
        self.app.open_home_game()
        self.app.level_menu.focus_set()

    def _refresh_resume(self, game_view, active):
        app = self.app
        if not active:
            self.hero_meta.pack_forget()
            return
        summary = resume_summary(
            bot_color=game_view.setup.bot_color, side_to_move=game_view.state.turn,
            fullmove_number=game_view.state.fullmove_number, bot_name=game_view.bot_name,
        )
        side = app.t("home.daily.white" if summary.side_to_move is Color.WHITE else "home.daily.black")
        if summary.against_bot:
            you = app.t("home.daily.white" if summary.human_color is Color.WHITE else "home.daily.black")
            text = app.t("home.play.meta_bot", side=you, opponent=summary.bot_name or app.t("home.play.bot"),
                         move=summary.move_number, turn=side)
        else:
            text = app.t("home.play.meta_local", move=summary.move_number, turn=side)
        self.hero_meta.configure(text=text)
        if not self.hero_meta.winfo_manager():
            self.hero_meta.pack(fill="x", pady=(0, 4), before=self.action_row)

    # ----- 2 · new today ------------------------------------------------------------
    def _build_daily_card(self, context):
        body = self._cards["daily_puzzle"].body
        row = self._frame(body)
        row.pack(fill="x")
        self.daily_preview = BoardPreview(row, self.app, size=132, orientation="white")
        self.daily_preview.pack(side="left", anchor="n", padx=(0, 12))
        facts = self._frame(row)
        facts.pack(side="left", fill="both", expand=True)
        self._daily_row = row
        self._daily_facts = facts
        self._daily_stacked = None
        self.daily_task = self._label(facts, "home.daily.loading", "text_primary", 11, "bold")
        self.daily_task.pack(fill="x")
        self.daily_themes = self._label(facts, "home.daily.loading", "text_muted", 9)
        self.daily_themes.pack(fill="x", pady=(4, 0))
        self.daily_state = self._label(facts, "home.daily.loading", "text_muted", 9)
        self.daily_state.pack(fill="x", pady=(4, 0))
        self.daily_action = self._theme_context.make_button(
            body, self.app.t("home.daily.solve"), self._daily_action, "accent",
        )
        self.daily_action.pack(fill="x", pady=(context.tokens.gap_default, context.tokens.gap_compact))
        self.daily_footer = self._label(body, "home.daily.loading", "text_muted", 9)
        self.daily_footer.pack(fill="x")
        self.daily = None
        self._daily_available = False
        row.bind("<Configure>", lambda event: self._layout_daily(event.width), add="+")

    def _layout_daily(self, width, *, force=False):
        # Preserve a readable fact column. Stack when accessibility scaling
        # or narrow cards cannot accommodate both the board and its facts.
        if width <= 1:
            return
        gap = self._theme_context.tokens.gap_default
        font = tkfont.Font(root=self, font=self.daily_task.cget("font"))
        # Account for the real translated task, including nonbreaking spaces
        # and Tk's label insets, before choosing side-by-side or stacked layout.
        title = str(self.daily_task.cget("text"))
        insets = 2 * sum(
            self.daily_task.winfo_pixels(str(self.daily_task.cget(option)))
            for option in ("padx", "borderwidth", "highlightthickness")
        )
        title_width = max((font.measure(line) for line in title.splitlines()), default=0) + insets
        min_facts = max(112, 8 * font.measure("M"), title_width)
        stacked = width < self.daily_preview.winfo_reqwidth() + gap + min_facts
        if self._daily_stacked == stacked and not force:
            return
        self._daily_stacked = stacked
        if self.daily_preview.winfo_manager():
            self.daily_preview.pack_configure(
                side="top" if stacked else "left", anchor="w" if stacked else "n",
                padx=0 if stacked else (0, gap), pady=(0, gap) if stacked else 0,
            )
        self._daily_facts.pack_configure(side="top" if stacked else "left", fill="both", expand=True)

    def _daily_action(self):
        if self._daily_available and self.daily is not None:
            self.app.open_daily_puzzle(self.daily.puzzle.puzzle_id)
        else:
            self.app._open_resources_dialog()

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
                self.daily_action.pack(fill="x", pady=(self._theme_context.tokens.gap_default,
                                                      self._theme_context.tokens.gap_compact), before=self.daily_footer)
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
            self.daily_action.pack(fill="x", pady=(self._theme_context.tokens.gap_default,
                                                      self._theme_context.tokens.gap_compact), before=self.daily_footer)
        footer_count = pack.manifest.count if isinstance(pack, IndexedPuzzlePack) else count
        footer_key = "home.daily.footer_demo" if self.catalogue_state is CatalogueState.DEMO else "home.daily.footer"
        self.daily_footer.configure(text=app.t(footer_key, count=self._format_count(footer_count)))
        if not self.daily_preview.winfo_manager():
            self.daily_preview.pack(side="left", anchor="n", padx=(0, 12), before=self.daily_task.master)
        self._layout_daily(self._daily_row.winfo_width(), force=True)
        try:
            position = daily.puzzle.start_state()
        except (ChessError, ValueError):
            position = daily.puzzle.initial_state()
        orientation = "white" if daily.player_color is Color.WHITE else "black"
        self.daily_preview.set_position(position, self.daily_task.cget("text"), orientation=orientation)

    # ----- 3 · keep going -----------------------------------------------------------
    def _training_progress_height(self, context):
        label_font = tkfont.Font(root=self, font=context.resolve_font(8))
        # Bento draws the label at the top and the bar near the centre.
        return 2 * label_font.metrics("linespace") + context.tokens.gap_relaxed

    def _build_training_card(self, context):
        body = self._cards["training"].body
        self.training_description = self._label(body, "home.training.description", "text_muted", 10)
        self.training_description.pack(fill="x", pady=(0, 8))
        self.route_title = self._plain(body, "text_primary", 10, "bold")
        self.route_canvas = ChainRoute(body, self.app.theme)
        self.training_progress = ProgressBar(
            body, value=None, context=context, height=self._training_progress_height(context),
        )
        self.training_progress.pack(fill="x", pady=(0, 8))
        self.training_empty = self._label(body, "home.training.start_hint", "text_muted", 9)
        self.training_empty.pack(fill="x")
        actions = self._frame(body)
        actions.pack(fill="x", pady=(8, 0))
        self.training_action = self._button(actions, "home.training.open", self._continue_training, "accent")
        self.training_action.pack(side="left", padx=(0, 8))
        self.review_action = self._theme_context.make_button(
            actions, self.app.t("home.training.review", count=0), self._start_review, "neutral",
        )

    def _latest_route(self, db):
        """The chain with the newest saved checkpoint, or the newest chain with none."""
        for chain in db.training_chains():
            saved = db.load_training_checkpoint(chain.chain_id)
            if saved is not None:
                return chain_route(chain, saved[0])
        return None

    def _continue_training(self):
        app = self.app
        if self.route is not None and app.db is not None and app._chain is None:
            chain = next((item for item in app.db.training_chains() if item.chain_id == self.route.chain_id), None)
            if chain is not None and app._activate_learning_chain(chain):
                return
        app.open_home_training()

    def _start_review(self):
        self.app._create_learning_chain(ChainKind.REVIEW)

    def _refresh_training(self, view):
        app = self.app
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
            self.training_empty.pack(fill="x", before=self.training_action.master)
        route = self.route
        if route is not None:
            try:
                name = app.t(route.name_key)
            except KeyError:
                name = route.name_key
            key = "home.chain.station" if route.next_number else "home.chain.done"
            self.route_title.configure(text=app.t(key, chain=name, n=route.next_number or route.total,
                                                  total=route.total))
            self.route_canvas.set_route(route)
            if not self.route_title.winfo_manager():
                self.route_title.pack(fill="x", before=self.training_description)
                self.route_canvas.pack(fill="x", pady=(4, 8), before=self.training_description)
            self.training_description.pack_forget()
            self.training_action.set_text(app.t("home.chain.continue" if route.next_number else "home.training.open"))
        else:
            self.route_title.pack_forget()
            self.route_canvas.pack_forget()
            if not self.training_description.winfo_manager():
                self.training_description.pack(fill="x", pady=(0, 8), before=self.training_progress
                                               if self.training_progress.winfo_manager() else self.training_empty)
            self.training_action.set_text(app.t("home.training.open"))
        due = view.due_review_count
        if due:
            self.review_action.set_text(app.t("home.training.review", count=due))
            if not self.review_action.winfo_manager():
                self.review_action.pack(side="left")
        else:
            self.review_action.pack_forget()

    def _build_progress_card(self, context):
        body = self._cards["progress"].body
        self.progress_empty = self._label(body, "home.progress.empty", "text_muted", 10)
        self.progress_empty.pack(fill="x", pady=(0, 8))
        metrics_row = self._frame(body)
        metrics_row.pack(fill="x")
        metrics_row.columnconfigure((0, 1, 2), weight=1, uniform="progress")
        self.metrics_container = metrics_row
        for column, key in enumerate(PROGRESS_METRICS):
            metric = BentoMetric(metrics_row, context, value="0", label=self.app.t(key))
            metric.grid(row=0, column=column, sticky="new", padx=(0, 8))
            if metric._text_label is not None:
                metric._text_label.configure(justify="left", anchor="w", wraplength=80)
                metric._text_label.bind("<Configure>", self._fit_wrap, add="+")
            self.metrics.append(metric)
        metrics_row.pack_forget()
        self.heatmap = ActivityHeatmap(body, self.app.theme)
        self.heatmap.pack(fill="x", pady=(10, 4))
        self.calendar_caption = self._plain(body, "text_muted", 9)
        self.calendar_caption.pack(fill="x")
        self.progress_footer = self._label(body, "home.progress.footer", "text_muted", 9)
        self.progress_footer.pack(fill="x", pady=(6, 0))

    def _refresh_progress(self, view, attempts, game_times):
        app = self.app
        today = local_day(datetime.now().astimezone())
        self.calendar = activity_calendar(attempts, game_times, today=today)
        self.heatmap.set_calendar(self.calendar)
        self.calendar_caption.configure(text=app.t(
            "home.calendar.caption", days=self.calendar.active_days, weeks=CALENDAR_WEEKS,
        ))
        game_count = view.recent_games.total_count
        solved = view.learning.overall.solved
        if game_count or view.learning.overall.graded:
            self.progress_empty.pack_forget()
            self.metrics[0].update_value(game_count)
            self.metrics[1].update_value(solved)
            self.metrics[2].update_value(view.learning.overall.clean)
            if not self.metrics_container.winfo_manager():
                self.metrics_container.pack(fill="x", before=self.heatmap)
        else:
            self.metrics_container.pack_forget()
            if not self.progress_empty.winfo_manager():
                self.progress_empty.pack(fill="x", pady=(0, 8), before=self.heatmap)

    # ----- device status ------------------------------------------------------------
    def _build_device_card(self, context):
        body = self._cards["device"].body
        self.device_rows = {}
        for key in ("engine", "catalogue", "network"):
            row = self._frame(body)
            row.pack(fill="x", pady=(0, 8))
            dot = tk.Canvas(row, width=10, height=10, highlightthickness=0, takefocus=0,
                            bg=context.resolve_color("card_bg"))
            dot.pack(side="left", anchor="n", pady=(4, 0), padx=(0, 10))
            status = tk.Label(row, text="", anchor="e",
                              bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_primary"),
                              font=("TkFixedFont", 9))
            status.pack(side="right", anchor="n", padx=(8, 0))
            text = self._frame(row)
            text.pack(side="left", fill="x", expand=True)
            title = self._label(text, f"home.device.{key}", "text_primary", 10, "bold")
            title.pack(fill="x")
            detail = tk.Label(text, text="", justify="left", anchor="w", wraplength=200,
                              bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
                              font=context.resolve_font(9, "normal"))
            detail.bind("<Configure>", self._fit_wrap, add="+")
            detail.pack(fill="x")
            self.device_rows[key] = (dot, detail, status, "idle")
        self.offline_feedback = self._plain(body, "text_muted", 9)
        self.resources_action = self._button(body, "home.device.open", self.app._open_resources_dialog)
        self.resources_action.pack(anchor="w", pady=(2, 0))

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
        elif state == "warn":
            # Partial state: ring plus centre dot in ink, distinct from idle and ok without relying on hue.
            dot.create_oval(1, 1, 9, 9, outline=theme.ink, width=2)
            dot.create_oval(3.5, 3.5, 6.5, 6.5, fill=theme.ink, outline="")
        else:
            fill = {"ok": theme.confirm, "error": theme.delete}.get(state, theme.muted_ink)
            dot.create_oval(1, 1, 9, 9, fill=fill, outline="")

    def _provisioning(self):
        queue = getattr(self.app, "_provisioning_queue", None)
        if queue is None:
            return False
        counts = queue.counts
        finished = counts["done"] + counts["errors"] + counts["cancelled"] + counts["stale"]
        return counts["submitted"] > finished

    def _engine_status(self):
        """Return (state, display name). Only a probed registry engine is READY (C2)."""
        app = self.app
        provisioning = self._provisioning()
        try:
            config = app._configured_engine(app.settings)
        except (EngineConfigError, KeyError, OSError, ValueError):
            availability = None
            profile_id = app.settings.engine_profile_id
            if profile_id is not None:
                try:
                    availability = app.engine_registry.availability(profile_id).value
                except (KeyError, AttributeError):
                    availability = None
            return classify_engine(configured=False, provisioning=provisioning, availability=availability), None
        if config.source == BUNDLED_ORIGIN:
            if provisioning:
                return EngineState.CHECKING, config.display_name
            if app._offline_engine_failed:
                return EngineState.FAILED, config.display_name
        verified = config.registry_reference is not None  # The UCI version field is optional.
        state = classify_engine(configured=True, is_mock=config.is_mock, verified=verified, provisioning=provisioning)
        return state, None if config.is_mock else config.display_name

    def _format_count(self, count):
        separator = " " if self.app.t.locale == "de" else ","
        return f"{count:,}".replace(",", separator)

    def _refresh_status(self, engine_state, engine_name, *, refresh_daily):
        app = self.app
        self.engine_state = engine_state
        pack = getattr(app, "pack", None)
        loading = bool(getattr(app, "_pack_loading", False))
        count = pack.manifest.count if isinstance(pack, IndexedPuzzlePack) else len(pack.puzzles) if pack else 0
        demo = pack is not None and pack.manifest.pack_id == DEMO_PACK_ID
        previous_catalogue = self.catalogue_state
        self.catalogue_state = catalogue = classify_catalogue(
            loading=loading, provisioning=self._provisioning(), count=count, demo=demo,
        )
        chips = [app.t("home.trust.offline"), app.t("home.trust.account"), app.t("home.trust.telemetry")]
        if engine_state is EngineState.READY:
            chips.append(app.t("home.trust.engine", engine=engine_name))
        self.trust.configure(text="  ·  ".join(chips))
        engine_row = {
            EngineState.READY: ("ok", "home.device.ready"),
            EngineState.UNVERIFIED: ("warn", "home.device.unverified"),
            EngineState.CHECKING: ("idle", "home.device.checking"),
            EngineState.FAILED: ("error", "home.device.failed"),
            EngineState.MISSING: ("error", "home.device.missing"),
        }[engine_state]
        self._set_device_row("engine", engine_row[0], engine_name or app.t("home.device.engine_bundled"),
                             app.t(engine_row[1]))
        catalogue_row = {
            CatalogueState.READY: ("ok", "home.device.ready"),
            CatalogueState.DEMO: ("warn", "home.device.demo"),
            CatalogueState.CHECKING: ("idle", "home.device.checking"),
            CatalogueState.MISSING: ("error", "home.device.missing"),
        }[catalogue]
        detail = (app.t("home.device.catalogue_count", count=self._format_count(count)) if count
                  else app.t("home.device.catalogue_none"))
        self._set_device_row("catalogue", catalogue_row[0], detail, app.t(catalogue_row[1]))
        self._set_device_row("network", "idle", app.t("home.device.network_detail"), app.t("home.device.not_needed"))
        if app.offline_problems:
            self.offline_feedback.configure(text=app.t("offline.problem", detail="; ".join(app.offline_problems)))
            if not self.offline_feedback.winfo_manager():
                self.offline_feedback.pack(fill="x", before=self.resources_action)
        else:
            self.offline_feedback.pack_forget()
        if refresh_daily or previous_catalogue is not catalogue or self._daily_pack is not pack:
            self._refresh_daily(pack, catalogue is CatalogueState.CHECKING, count)
            self._daily_pack = pack

    # ----- 4 · find again -----------------------------------------------------------
    def _build_library_card(self, context):
        body = self._cards["library"].body
        self.library_description = self._label(body, "home.recent.empty", "text_muted", 10)
        self.library_description.pack(fill="x", pady=(0, 8))
        self.recent_list = self._frame(body)
        self.recent_list.pack(fill="x")
        self._recent_rows = []
        actions = self._frame(body)
        actions.pack(fill="x", pady=(8, 0))
        self._button(actions, "button.library", self.app._open_library, "accent").pack(side="left", padx=(0, 8))
        self._button(actions, "study.workspace.open_workspace", self.app.open_study_workspace).pack(side="left")

    def _kind_label(self, kind):
        return self.app.t(f"home.recent.kind.{kind.value}")

    def _entry_text(self, entry):
        app = self.app
        if entry.kind is RecentKind.GAME:
            title = entry.title or app.t("home.recent.game_untitled", id=entry.item_id)
            return title, app.t("home.recent.unfinished") if entry.detail == "*" else entry.detail
        if entry.kind is RecentKind.ANALYSIS:
            return app.t("home.recent.analysis_title", id=entry.title), entry.detail
        if entry.kind is RecentKind.STUDY:
            return entry.title, app.t("home.recent.study_games", count=entry.detail)
        if entry.kind is RecentKind.REPERTOIRE:
            side = app.t("home.daily.white" if entry.detail == Color.WHITE.value else "home.daily.black")
            return entry.title or app.t("home.recent.kind.repertoire"), side
        return entry.title or app.t("home.recent.kind.position"), ""

    def _format_when(self, moment):
        if moment is None:
            return ""
        local = moment.astimezone()
        return local.strftime("%d.%m.%Y") if self.app.t.locale == "de" else local.strftime("%b %d, %Y")

    def _render_recent(self):
        for row in self._recent_rows:
            row.destroy()
        self._recent_rows = []
        self._themed_frames = [(frame, role) for frame, role in self._themed_frames if frame.winfo_exists()]
        self._themed_labels = [item for item in self._themed_labels if item[0].winfo_exists()]
        self._themed_buttons = [item for item in self._themed_buttons if item[0].winfo_exists()]
        context = self._theme_context
        for entry in self.recent:
            row = self._frame(self.recent_list)
            row.pack(fill="x", pady=(0, 6))
            row.columnconfigure(1, weight=1)
            kind = tk.Label(row, text=self._kind_label(entry.kind).upper(), anchor="w", width=10,
                            bg=context.resolve_color("card_bg"), fg=context.resolve_color("text_muted"),
                            font=context.resolve_font(8, "bold"))
            kind.grid(row=0, column=0, sticky="w", padx=(0, 8))
            self._themed_labels.append((kind, None, "text_muted", 8, "bold", "card_bg"))
            title, detail = self._entry_text(entry)
            text = self._plain(row, "text_primary", 10)
            text.configure(text=" · ".join(part for part in (title, detail, self._format_when(entry.when)) if part))
            text.grid(row=0, column=1, sticky="ew")
            button = context.make_button(row, self.app.t("home.recent.open"), lambda e=entry: self.open_recent(e),
                                         "neutral")
            button.grid(row=0, column=2, sticky="e", padx=(8, 0))
            self._themed_buttons.append((button, "home.recent.open"))
            self.track_actions(row)
            self._recent_rows.append(row)
        if self.recent:
            self.library_description.pack_forget()
        elif not self.library_description.winfo_manager():
            self.library_description.pack(fill="x", pady=(0, 8), before=self.recent_list)

    def open_recent(self, entry):
        """Open a recent item read-only where possible; nothing replaces the live game.

        Library kinds go through the shared ``LIBRARY_OPEN`` command, the same
        handler as the unified library (revision check included, ADR-008 E4).
        Analysis reports have no library kind and open their report dialog.
        """
        app = self.app
        if app.db is None:
            return
        if entry.kind is RecentKind.ANALYSIS:
            try:
                self._open_analysis_report(entry.item_id)
            except (StorageError, sqlite3.Error, ValueError, KeyError) as error:
                app.interaction_text.set(app.t("library.error", error=error))
                self.refresh()
            return
        result = app.command_bus.dispatch(
            CommandId.LIBRARY_OPEN,
            CommandContext(entity_id=entry.item_id, expected_revision=entry.revision),
            {"kind": LibraryKind(entry.kind.value)},
        )
        if result.status is not CommandStatus.OK:
            detail = result.error.detail if result.error is not None else result.status.value
            app.interaction_text.set(app.t("library.error", error=detail))
            self.refresh()

    def _open_analysis_report(self, run_id):
        from functools import partial

        from .analysis_dialog import AnalysisDialog

        app = self.app
        _game_id, report = app.db.load_analysis_report(run_id)
        dialog = AnalysisDialog(app.root, app.t, report, app.theme.acetate,
                                partial(app._save_training_position, report.job_id),
                                explain_position=app._explain_analysis_result)
        modal_session.wait_modal(app.root, dialog.window)

    def _build_analysis_card(self, context):
        body = self._cards["analysis"].body
        self.analysis_description = self._label(body, "home.analysis.description", "text_muted", 10)
        self.analysis_description.pack(fill="x", pady=(0, 8))
        self.analysis_last = self._plain(body, "text_primary", 10)
        actions = self._frame(body)
        actions.pack(fill="x")
        self._button(actions, "analysis.workspace.open", self.app.open_analysis, "accent").pack(
            side="left", padx=(0, 8))
        self.analysis_archive = self._theme_context.make_button(
            actions, self.app.t("home.analysis.last_open"), self._open_last_analysis, "neutral",
        )
        self._last_report = None

    def _open_last_analysis(self):
        if self._last_report is not None:
            self.open_recent(self._last_report)

    def _refresh_analysis(self, reports):
        app = self.app
        if reports:
            report = reports[0]
            self._last_report = recent_entries(analyses=(report,), limit=1)[0]
            when = self._format_when(parse_timestamp(report.created_utc))
            self.analysis_last.configure(text=app.t(
                "home.analysis.last", id=report.source_game_id, engine=report.engine_name,
                count=report.position_count, date=when,
            ))
            if not self.analysis_last.winfo_manager():
                self.analysis_last.pack(fill="x", pady=(0, 8), after=self.analysis_description)
            if not self.analysis_archive.winfo_manager():
                self.analysis_archive.pack(side="left")
        else:
            self._last_report = None
            self.analysis_last.pack_forget()
            self.analysis_archive.pack_forget()

    # ----- 5 · discover -------------------------------------------------------------
    def _build_openings_card(self, context):
        body = self._cards["openings"].body
        self._button(body, "home.open_openings", self.app._open_opening_lab, "neutral").pack(anchor="w")

    def _build_endgames_card(self, context):
        body = self._cards["endgames"].body
        self._button(body, "home.open_endgames", self.app._open_endgame_lab, "neutral").pack(anchor="w")

    def _build_ecosystem_card(self, context):
        """Compact shared software catalogue (ADR-008, E5): local data only, links only in the catalogue.

        Names and logos come from the bundled ``ECOSYSTEM_CATALOG.json`` of Glide
        Shell; nothing is fetched. External pages open only from the catalogue
        dialog after a deliberate click.
        """
        body = self._cards["ecosystem"].body
        try:
            catalog = software_catalog.load_ecosystem()
            products = tuple(catalog.products())
        except (OSError, ValueError):
            catalog, products = None, ()
        self.ecosystem_products = tuple(product.name for product in products)
        self.ecosystem_logos = []
        if products:
            row = self._frame(body)
            row.pack(fill="x", pady=(0, 8))
            provider = CatalogLogoProvider(row, catalog=catalog, size=ECOSYSTEM_LOGO_SIZE)
            for product in products:
                photo = provider(product)
                if photo is None:
                    continue
                logo = tk.Label(row, image=photo, bd=0, highlightthickness=0,
                                bg=context.resolve_color("card_bg"), takefocus=0)
                logo.image = photo
                logo.product_id = product.id
                logo.pack(side="left", padx=(0, 8))
                self.ecosystem_logos.append(logo)
        self.ecosystem_description = self._plain(body, "text_muted", 10)
        self.ecosystem_description.pack(fill="x", pady=(0, 8))
        self._button(body, "home.open_catalog", self.app.show_software, "neutral").pack(anchor="w")

    def _ecosystem_text(self):
        app = self.app
        names = self.ecosystem_products
        if not names:
            return app.t("home.ecosystem.unavailable")
        joined = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {app.t('home.ecosystem.and')} {names[-1]}"
        return app.t("home.ecosystem.description", products=joined)

    # ----- text, theme, refresh -------------------------------------------------------
    def _update_text(self):
        app = self.app
        self._locale = app.t.locale
        for key, title_key in self._card_title_keys.items():
            card = self._cards[key]
            card.spec.title = app.t(title_key)
            header = card.set_header(card.spec.title, card.spec.icon, card.spec.subtitle, card.spec.heading_action)
            # Bento 0.5.2 re-packs a replaced header after the body; keep title -> content order (C4).
            header.pack_configure(before=card.body)
            if key == "play":
                # Relabelling may rebuild BentoHeader; preserve hero order and inset.
                self.headline.pack_configure(before=header)
                header.pack_configure(padx=(0, self._hero_reserve or 0))
        for label, key, _color, _size, _emphasis, _bg in self._themed_labels:
            if key is None:
                continue
            if label is self.intro and getattr(self, "_hero_intro_key", None):
                label.configure(text=app.t(self._hero_intro_key))
                continue
            label.configure(text=app.t(key))
        for button, key in self._themed_buttons:
            button.set_text(app.t(key))
        self.ecosystem_description.configure(text=self._ecosystem_text())
        for metric, key in zip(self.metrics, PROGRESS_METRICS,
                               strict=True):
            metric.label_str = app.t(key)
            metric._text_label.configure(text=metric.label_str)
        self._render_headline()
        self._layout_hero(self._hero_body.winfo_width())

    def _apply_theme(self, context, roles):
        card_bg = context.resolve_color("card_bg")
        for frame, role in self._themed_frames:
            frame.configure(bg=context.resolve_color(role))
        for label, _key, color_role, size, emphasis, bg_role in self._themed_labels:
            label.configure(
                bg=context.resolve_color(bg_role),
                fg=context.resolve_color(color_role),
                font=context.resolve_font(size, emphasis) if label is not self.trust else ("TkFixedFont", 9),
            )
        for button in (
            *(button for button, _key in self._themed_buttons),
            self.daily_action, self.review_action, self.analysis_archive,
        ):
            button.configure(height=max(SIZES["medium"], self._button_font.metrics("linespace") + 12))
            button.set_theme(roles)
            button.set_text(button.text)
        for logo in self.ecosystem_logos:
            logo.configure(bg=card_bg)
        if self.training_progress is not None:
            self.training_progress.configure(height=self._training_progress_height(context))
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
        theme = self.app.theme
        self.daily_preview.set_theme(theme)
        self._layout_daily(self._daily_row.winfo_width())
        self.route_canvas.set_theme(theme)
        self.heatmap.set_theme(theme)
        self.trust.configure(bg=card_bg, fg=context.resolve_color("text_muted"))
        if (theme.view_title, theme.is_dark) != (self._mascot_color, self._mascot_dark):
            size = self._mascot_photo.width()
            self._mascot_photos = {px: branding.dashboard_mascot_photo(
                self._cards["play"], px, color=theme.view_title, dark=theme.is_dark)
                for px in branding.DASHBOARD_MASCOT_SIZES}
            self._mascot_photo = self._mascot_photos[size]
            self.hero_mascot.configure(image=self._mascot_photo)
            self._mascot_color = theme.view_title
            self._mascot_dark = theme.is_dark
        self.hero_mascot.configure(bg=card_bg)
        self._render_headline()
        for _key, (dot, detail, status, state) in self.device_rows.items():
            dot.configure(bg=card_bg)
            detail.configure(bg=card_bg, fg=context.resolve_color("text_muted"), font=context.resolve_font(9, "normal"))
            status.configure(bg=card_bg, fg=context.resolve_color("text_primary"))
            self._paint_dot(dot, state)

    def _has_active_game(self, game_view):
        return (
            game_view.can_undo or game_view.can_redo or game_view.clock is not None
            or self.app._saved_session is not None
        )

    def refresh_resources(self, *, active=None, refresh_daily=False):
        app = self.app
        if active is None:
            active = self._has_active_game(app.controller.view())
        engine_state, engine_name = self._engine_status()
        engine_ready = engine_state in {EngineState.READY, EngineState.UNVERIFIED}
        self._refresh_status(engine_state, engine_name, refresh_daily=refresh_daily)
        action_key = (
            "home.hero.continue" if active else
            "home.hero.start_bot" if engine_ready else
            "home.hero.configure_engine"
        )
        self.primary_action.set_text(app.t(action_key))
        # Title describes the real session, including local play without an engine.
        title_key = "home.hero.continue" if active else "home.hero.title"
        card = self._cards["play"]
        self._card_title_keys["play"] = title_key
        title = app.t(title_key)
        if card.spec.title != title:
            card.spec.title = title
            header = card.set_header(title, card.spec.icon, card.spec.subtitle, card.spec.heading_action)
            self.headline.pack_configure(before=header)
            header.pack_configure(before=card.body, padx=(0, self._hero_reserve or 0))
        self._layout_hero(self._hero_body.winfo_width())
        self._schedule_band_alignment()
        intro_key = (
            "home.hero.active_intro" if active else
            "home.hero.ready_intro" if engine_ready else
            "home.hero.checking_intro" if engine_state is EngineState.CHECKING else
            "home.hero.setup_intro"
        )
        self._hero_intro_key = intro_key
        self.intro.configure(text=app.t(intro_key))

    def refresh(self):
        app = self.app
        game_view = app.controller.view()
        active = self._has_active_game(game_view)
        self.refresh_resources(active=active, refresh_daily=True)
        self._refresh_resume(game_view, active)

        self.library_description.configure(text=app.t("home.recent.empty"))
        self.training_description.configure(text=app.t("home.training.description"))
        self.progress_empty.configure(text=app.t("home.progress.empty"))
        self.training_empty.configure(text=app.t("home.training.start_hint"))
        db = app.db
        try:
            if db is None:
                raise StorageError("no profile")
            self.dashboard_view = view = build_dashboard_view(
                db, active_game_label=app.t("home.hero.continue") if active else None,
            )
            attempts = db.training_attempts()
            game_times = [parse_timestamp(row[1]) for row in db.list_games()]
            reports = db.analysis_reports()
            self.recent = recent_entries(
                db.game_summaries(limit=4), reports[:4], db.studies.summaries(limit=4),
                db.saved_positions(limit=4), db.repertoires.summaries(limit=4),
            )
            self.route = self._latest_route(db)
        except (StorageError, sqlite3.Error, ValueError):
            self._show_unavailable()
            return
        self._refresh_training(view)
        self._refresh_progress(view, attempts, game_times)
        self._refresh_analysis(reports)
        self._render_recent()

    def _show_unavailable(self):
        """Unreadable data is not the same as no data: say so, show no zeros."""
        app = self.app
        self.dashboard_view = None
        self.recent = ()
        self.route = None
        unavailable = app.t("home.data_unavailable")
        self.library_description.configure(text=unavailable)
        self.progress_empty.configure(text=unavailable)
        self.training_description.configure(text=unavailable)
        self.training_progress.pack_forget()
        self.training_empty.configure(text=unavailable)
        self.training_empty.pack(fill="x", before=self.training_action.master)
        self.route_title.pack_forget()
        self.route_canvas.pack_forget()
        self.review_action.pack_forget()
        self.metrics_container.pack_forget()
        if not self.progress_empty.winfo_manager():
            self.progress_empty.pack(fill="x", pady=(0, 8), before=self.heatmap)
        self.heatmap.set_calendar(None)
        self.calendar_caption.configure(text="")
        self._refresh_analysis(())
        self._render_recent()
