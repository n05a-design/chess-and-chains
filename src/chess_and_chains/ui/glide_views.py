# SPDX-License-Identifier: MPL-2.0
"""Glide views for the Chess & Chains home and software catalog."""
from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import ttk
from webbrowser import open_new_tab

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

from ..storage import StorageError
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
        self._build()

    def set_theme(self, roles):
        self.configure(bg=roles["bg"])
        self.canvas.configure(bg=roles["bg"])
        self.content.configure(bg=roles["bg"])
        for child in self.content.winfo_children():
            child.destroy()
        self._build()

    def _build(self):
        app = self.app
        context = bento_context(app, self)
        self.dashboard = grid = BentoGrid(self.content, context)
        grid.pack(fill="x")
        tk.Label(self.content, textvariable=app.interaction_text, bg=app.theme.window,
                 fg=app.theme.ink, font=context.resolve_font(10), justify="left", wraplength=420
                 ).pack(fill="x", side="bottom", padx=12, pady=6)
        t = app.t
        cards = [
            ("play", t("tab.play"), "featured", 2, t("home.open_board"), app.open_home_game),
            ("training", t("home.training"), "featured", 2, t("tab.puzzles"), app.open_home_training),
            ("analysis", t("home.analysis"), "standard", 1, t("analysis.position"), app._analyse_position),
            ("archive", t("home.archive"), "standard", 1, t("button.library"), app._open_library),
            ("studies", t("study.title"), "standard", 1, t("home.open_studies"), app._open_studies),
            ("openings", t("opening.menu"), "compact", 1, t("home.open_openings"), app._open_opening_lab),
            ("ecosystem", t("home.software"), "compact", 1, t("home.open_catalog"), app.show_software),
        ]
        self.training_progress = None
        for order, (key, title, variant, span, caption, command) in enumerate(cards):
            spec = BentoCardSpec(key, title=title, variant=variant, span=span, order=order,
                                 weight={"featured": 4, "standard": 2, "compact": 1}[variant])
            card = BentoCard(grid, context, spec=spec)
            action = context.make_button(card.body, caption, command, "accent" if key == "play" else "neutral")
            action.pack(anchor="w")
            if key == "play":
                self.open_board = action
                new = context.make_button(card.body, t("button.new_game"), app._new_game, "neutral")
                new.pack(anchor="w", pady=(8, 0))
            elif key == "training" and app.db is not None:
                self.training_progress = ProgressBar(card.body, value=None, context=context)
                self.training_progress.pack(fill="x", pady=(10, 0))
            self.track_actions(card)
            grid.add_card(card)

        self.metrics = []
        if app.db is not None:
            for index, key in enumerate(("home.games_saved", "home.puzzles_solved"), start=len(cards)):
                spec = BentoCardSpec(key, variant="compact", order=index, weight=1)
                card = BentoCard(grid, context, spec=spec)
                metric = BentoMetric(card.body, context, label=t(key), value="—")
                metric.pack(fill="x")
                self.metrics.append(metric)
                grid.add_card(card)

        self.refresh()

    def refresh(self):
        app = self.app
        active = app.game.can_undo or app.game.can_redo or app.controller.view().clock is not None or app._saved_session is not None
        self.open_board.set_text(app.t("home.continue" if active else "home.open_board"))
        if self.metrics:
            stats = get_statistics(app.db)
            values = (stats.games_saved, stats.puzzles_solved) if stats else ("—", "—")
            for metric, value in zip(self.metrics, values):
                metric.update_value(value)
            update_training_progress(self.training_progress, stats, app.t)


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
