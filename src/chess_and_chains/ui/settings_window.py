"""Chess & Chains settings window on the shared Glide SettingsView (Bento 0.8.0).

The window is the target of the navigation footer button, of
``Cmd/Ctrl+,`` and of ``ChessApp.open_settings(category)``. It only *describes*
existing Chess & Chains preferences through the framework contracts
(``glide_shell.settings_registry``, ``glide_bento.settings_view``,
``glide_bento.license_view``); storage and application stay with the host:

* values are read from ``storage.settings.Settings`` and written through
  ``ChessApp.apply_appearance`` / ``ChessApp.set_nav_state`` (unchanged
  persistence, unchanged field names);
* only categories that hold settings or a host page are shown (no empty
  category);
* "About", "More projects" and "Licence" are footer pages from
  ``product_pages`` and ``license_pages``;
* licensing is read-only: no premium feature is registered, nothing is locked
  (``is_entitled`` is not passed), no licence file can be imported because no
  production verifier exists. Every chess function stays free.
* one scroll router per window: the content canvas is registered with the
  window's ``glide_shell.workspaces.ScrollRouter`` (again after every rebuild
  of the view), and the view's own ``bind_all`` wheel fallback is retired so a
  wheel turn is handled exactly once and no global binding outlives the window.

SPDX-License-Identifier: MPL-2.0
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import re
import tkinter as tk
from typing import TYPE_CHECKING, Any, Callable

from glide_bento.license_view import license_pages
from glide_bento.settings_view import SettingsView, product_pages
from glide_shell import licensing, modal_session, software_catalog
from glide_shell import settings_registry as sr
from glide_shell.software_catalog import AppInfo
from glide_shell.workspaces import ScrollRouter

from ..i18n import Translator
from .dropdown import GlideDropdown
from .theme import (
    ACCENT_CHOICES,
    BACKGROUND_CHOICES,
    FONT_SCALE_CHOICES,
    FONT_WEIGHT_CHOICES,
    RADIUS_CHOICES,
    THEME_OPTIONS,
)

if TYPE_CHECKING:  # pragma: no cover
    from .app import ChessApp

PRODUCT_ID = "chess-and-chains"
LANGUAGES = ("de", "en")
# Chess & Chains has no premium feature. Free functions are never listed here.
PREMIUM_FEATURES: frozenset[str] = frozenset()
DROPDOWN_ABOVE = 3
DEFAULT_SEARCH_CHARS = 28  # SettingsView default; the host only narrows it
MIN_SEARCH_CHARS = 8
WHEEL_SEQUENCES = ("<MouseWheel>", "<Button-4>", "<Button-5>")

# Settings shown in the window, in category order. Keys are storage.settings.Settings fields.
APPEARANCE_KEYS = ("theme_id", "accent_choice", "background_choice", "radius_choice")
BOARD_KEYS = ("board_design_choice", "board_perspective", "piece_set")
DISPLAY_KEYS = ("font_scale_choice", "font_weight_choice", "animations_enabled")
NAVIGATION_KEYS = ("nav_sidebar_state", "hints_visible")
SETTING_KEYS = ("locale",) + APPEARANCE_KEYS + BOARD_KEYS + DISPLAY_KEYS + NAVIGATION_KEYS

_LABELS: dict[str, dict[str, str]] = {
    "locale": {"de": "Sprache", "en": "Language"},
    "theme_id": {"de": "Design", "en": "Theme"},
    "accent_choice": {"de": "Themenfarbe", "en": "Theme colour"},
    "background_choice": {"de": "Hintergrund", "en": "Background"},
    "radius_choice": {"de": "Eckenradius", "en": "Corner radius"},
    "board_design_choice": {"de": "Brettdesign", "en": "Board design"},
    "board_perspective": {"de": "Perspektive", "en": "Perspective"},
    "piece_set": {"de": "Figurenset", "en": "Piece set"},
    "font_scale_choice": {"de": "Schriftgröße", "en": "Font size"},
    "font_weight_choice": {"de": "Schriftgewicht", "en": "Font weight"},
    "animations_enabled": {"de": "Animationen", "en": "Animations"},
    "nav_sidebar_state": {"de": "Navigation", "en": "Navigation"},
    "hints_visible": {"de": "Hinweise anzeigen", "en": "Show hints"},
}
_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "nav_sidebar_state": {
        "de": "Globale Seitenleiste. Das Brett nutzt sein eigenes Seitenfeld und ändert diese Wahl nicht.",
        "en": "Global sidebar. The board uses its own side panel and leaves this choice unchanged.",
    },
}
_CARDS = (
    ("general", "language", {"de": "Sprache", "en": "Language"}),
    ("appearance", "theme", {"de": "Design und Farbe", "en": "Theme and colour"}),
    ("board", "board", {"de": "Schachbrett", "en": "Chessboard"}),
    ("accessibility", "display", {"de": "Darstellung", "en": "Display"}),
    ("interaction", "navigation", {"de": "Navigation und Hinweise", "en": "Navigation and hints"}),
)
_GROUP = {"locale": "language", **{k: "theme" for k in APPEARANCE_KEYS}, **{k: "board" for k in BOARD_KEYS},
          **{k: "display" for k in DISPLAY_KEYS}, **{k: "navigation" for k in NAVIGATION_KEYS}}
_CATEGORY = {"language": "general", "theme": "appearance", "board": "board", "display": "accessibility",
             "navigation": "interaction"}
BOARD_CATEGORY = sr.SettingsCategory(
    "board", "Board", symbol="settings.app", order=25,
    labels={"de": "Schachbrett", "en": "Chessboard"},
    description="Board design, perspective and pieces.",
    descriptions={"de": "Brettdesign, Perspektive und Figuren.", "en": "Board design, perspective and pieces."},
)
STANDARD_IDS = ("general", "appearance", "interaction", "accessibility", "license", "about", "ecosystem")


def _choices(key: str, has_custom_board: bool) -> dict[str, dict[str, str]]:
    """Choice id -> label per language, in display order."""
    def from_catalog(items) -> dict[str, dict[str, str]]:
        return {lang: {item[0]: Translator(lang)(item[1]) for item in items} for lang in LANGUAGES}

    static: dict[str, dict[str, dict[str, str]]] = {
        "locale": {lang: {"de": "Deutsch", "en": "English"} for lang in LANGUAGES},
        "board_perspective": {"de": {"2d": "Vogelperspektive (2D)", "3d": "Räumlich (3D)"},
                              "en": {"2d": "Top-down (2D)", "3d": "Spatial (3D)"}},
        "piece_set": {"de": {"original": "Original", "top": "Draufsicht", "classic": "Klassisch"},
                      "en": {"original": "Original", "top": "Top view", "classic": "Classic"}},
        "nav_sidebar_state": {"de": {"expanded": "Ausgeklappt", "compact": "Kompakt", "hidden": "Ausgeblendet"},
                              "en": {"expanded": "Expanded", "compact": "Compact", "hidden": "Hidden"}},
    }
    if key in static:
        return static[key]
    if key == "board_design_choice":
        names = {"de": {"standard": "Standard", "marble": "Marmor"}, "en": {"standard": "Standard", "marble": "Marble"}}
        if has_custom_board:
            names["de"]["custom"], names["en"]["custom"] = "Benutzerdefiniert", "Custom"
        return names
    catalog = {"theme_id": THEME_OPTIONS, "accent_choice": ACCENT_CHOICES, "background_choice": BACKGROUND_CHOICES,
               "radius_choice": RADIUS_CHOICES, "font_scale_choice": FONT_SCALE_CHOICES,
               "font_weight_choice": FONT_WEIGHT_CHOICES}
    return from_catalog(catalog[key])


def build_registry(*, has_custom_board: bool = False) -> sr.SettingsRegistry:
    """Describe the existing Chess & Chains preferences. Tk-free."""
    settings = []
    for order, key in enumerate(SETTING_KEYS):
        group = _GROUP[key]
        options = dict(category=_CATEGORY[group], order=order, labels=_LABELS[key],
                       descriptions=_DESCRIPTIONS.get(key))
        if key in ("animations_enabled", "hints_visible"):
            settings.append(sr.Setting(key, "bool", True, group, _LABELS[key]["en"], **options))
            continue
        names = _choices(key, has_custom_board)
        ids = tuple(names["en"])
        default = {"theme_id": "light", "locale": "en", "nav_sidebar_state": "expanded"}.get(key, ids[0])
        if key in ("accent_choice", "background_choice"):
            default = ids[0]
        elif key in ("radius_choice", "font_scale_choice", "font_weight_choice", "board_design_choice"):
            default = "standard"
        settings.append(sr.Setting(key, "choice", default, group, _LABELS[key]["en"], choices=ids,
                                   choice_labels=names, **options))
    registry = sr.SettingsRegistry(settings, categories=sr.standard_categories(*STANDARD_IDS) + [BOARD_CATEGORY])
    for category, card_id, labels in _CARDS:
        registry.register_card(sr.SettingsCard(card_id, category, labels["en"], labels=labels))
    return registry


def current_values(app: "ChessApp", registry: sr.SettingsRegistry) -> dict[str, Any]:
    """Stored values, normalised to the registered choices (no value is rewritten on disk)."""
    stored = app.settings
    values: dict[str, Any] = {key: getattr(stored, key, None) for key in SETTING_KEYS}
    values["locale"] = app.t.locale
    if values["theme_id"] == "w06-provisional":
        values["theme_id"] = "light"
    values["nav_sidebar_state"] = app.nav_state()
    if hasattr(app, "board"):
        values["board_design_choice"] = app.board.board_design
        values["board_perspective"] = app.board.perspective
        values["piece_set"] = getattr(app.board, "piece_set", values["piece_set"])
    for key in SETTING_KEYS:
        setting = registry.get(key)
        if setting.kind == "choice" and values[key] not in setting.choices:
            values[key] = setting.default
    return values


def save_values(app: "ChessApp", before: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    """Write changed values through the existing host paths. Returns the applied changes."""
    changes = {key: values[key] for key in SETTING_KEYS if values.get(key) != before.get(key)}
    nav = changes.pop("nav_sidebar_state", None)
    if changes:
        app.apply_appearance(**changes, persist=True)
    if nav is not None:
        app.set_nav_state(nav)
        changes["nav_sidebar_state"] = nav
    return changes


def app_info() -> AppInfo:
    from .. import __version__

    return AppInfo(product_id=PRODUCT_ID, name="Chess & Chains", version=__version__, status="development")


def build_pages(app: "ChessApp", entitlements: licensing.Entitlements, *, on_link: Callable[[str], Any]) -> dict:
    t = app.t
    about = {
        "tagline": t("about.body"),
        "credits": (t("about.credit_code"), t("about.credit_design")),
        "extra_links": ((t("about.github"), "https://github.com/n05a-design"),
                        (t("about.website"), "https://shaye.de/"),
                        (t("about.instagram"), "https://www.instagram.com/off.shaye/")),
        "license_text": "MPL-2.0",
    }
    pages = product_pages(software_catalog.load_ecosystem(), PRODUCT_ID, app_info(), on_link=on_link, about=about)
    pages.update(license_pages(entitlements))
    return pages


class SettingsWindow:
    """One settings window per app; ``open(category)`` raises the existing one."""

    def __init__(self, app: "ChessApp", *, on_link: Callable[[str], Any] | None = None,
                 entitlements: licensing.Entitlements | None = None) -> None:
        from webbrowser import open_new_tab

        from .glide_views import bento_context

        self.app = app
        self.entitlements = entitlements or licensing.Entitlements(PRODUCT_ID, PREMIUM_FEATURES)
        self.registry = build_registry(has_custom_board=app._custom_board_artwork is not None)
        self.before = current_values(app, self.registry)
        self.draft = sr.SettingsDraft(self.registry, self.before)
        t = app.t
        self.dialog = modal_session.create_dialog(app.root, t("header.settings"), background=app.theme.window,
                                                  transient=True)
        self.dialog.geometry("980x680")
        self.dialog.minsize(560, 460)
        self.context = bento_context(app, self.dialog)
        self.view = SettingsView(
            self.dialog, self.context, self.registry, self.draft, language=t.locale,
            title=t("header.settings"), pages=build_pages(app, self.entitlements, on_link=on_link or open_new_tab),
            renderers=self._renderers(), on_save=self._save, on_close=self.close,
        )
        self.view.pack(fill="both", expand=True)
        self._adopt_scroll_router()
        self.view.bind("<Configure>", self._fit_header, add="+")
        self.dialog.protocol("WM_DELETE_WINDOW", self.close)
        self.dialog.bind("<Escape>", lambda _e: self.close(), add="+")
        self.dialog.bind("<Destroy>", self._on_destroy, add="+")

    # -- scrolling ---------------------------------------------------------
    def _adopt_scroll_router(self) -> None:
        """Make the window's ScrollRouter the only wheel handler of the view (S01).

        ``SettingsView`` (Bento 0.8.0, managed framework file, not edited here)
        binds the wheel app-wide on pointer entry and rebuilds its canvas on every
        theme or language change. The host therefore registers the current canvas
        with the one router of this toplevel and removes the view's own fallback.
        """
        view = self.view
        if not view.winfo_exists():
            return
        ScrollRouter.for_widget(view).register(view.canvas)
        for widget in (view.canvas, view.content):
            for sequence in ("<Enter>", "<Leave>"):
                widget.unbind(sequence)
        # The framework view calls ``unbind_all`` on every rebuild and on destroy and
        # binds app-wide on pointer entry. Those calls are application-wide and would
        # also remove wheel bindings of other windows or components. The host
        # replaces the two instance hooks (no framework file is edited): the router is
        # the only wheel handler, and the view only ever retires its own binding.
        self._track_view_wheel_commands()
        view._wheel_on = lambda _event=None: None  # type: ignore[method-assign]
        view._wheel_off = lambda _event=None: self._retire_view_wheel()  # type: ignore[method-assign]
        self._retire_view_wheel()

    def _track_view_wheel_commands(self) -> None:
        """Record the Tcl command name of every ``view._wheel`` callback the view binds app-wide.

        ``Misc.bind_all`` registers the callback on the *root* and returns its unique
        command name, so the name is only known at bind time. The host wraps the
        view's own ``bind_all`` once (instance level, no framework file is edited);
        a callback counts as the view's only when it is exactly this view's bound
        ``_wheel`` method.
        """
        view = self.view
        if getattr(view, "_cc_wheel_tracking", None) is not None:
            return
        original = view.bind_all
        owned: set[str] = set()

        def bind_all(sequence=None, func=None, add=None):
            funcid = original(sequence, func, add)
            if (func is not None and not isinstance(func, str) and funcid
                    and getattr(func, "__self__", None) is view
                    and getattr(func, "__func__", None) is type(view)._wheel):
                owned.add(str(funcid))
            return funcid

        view.bind_all = bind_all  # type: ignore[method-assign]
        view._cc_wheel_tracking = owned

    def _retire_view_wheel(self) -> None:
        """Remove the app-wide wheel binding of this view only, never a foreign one.

        Identity is the Tcl command name recorded when the view registered its own
        ``_wheel`` callback (``_track_view_wheel_commands``). Only script lines that
        call one of *those* commands are dropped; a foreign callback that merely
        carries the method name ``_wheel`` has another name, and every other line of
        a mixed binding is written back unchanged. The view's commands are then deleted.
        """
        view = self.view
        owned = getattr(view, "_cc_wheel_tracking", None)
        if not owned:
            return
        pattern = re.compile(r"(?<![\w])(?:%s)(?![\w])" % "|".join(re.escape(name) for name in owned))
        for sequence in WHEEL_SEQUENCES:
            try:
                script = view.bind_all(sequence)
                if not script or not pattern.search(script):
                    continue
                kept = [line for line in script.splitlines() if line.strip() and not pattern.search(line)]
                view.tk.call("bind", "all", sequence, "\n".join(kept) + "\n" if kept else "")
            except tk.TclError:
                continue
        root = view._root()
        for name in sorted(owned):
            try:
                view.tk.deletecommand(name)
            except tk.TclError:
                pass
            try:  # keep the root's command list consistent so its teardown never double-deletes
                root._tclCommands.remove(name)
            except (AttributeError, ValueError):
                pass
        owned.clear()

    # -- responsive header ---------------------------------------------------
    def _fit_header(self, _event: tk.Event | None = None) -> None:
        """Keep title, search hint and search field side by side on narrow windows (S03).

        The view packs title (left) and search field plus hint (right) with a fixed
        28-character field, so below roughly 600 px they overlap. The documented
        host hook is the field's width option: it shrinks with the window and
        never drops below ``MIN_SEARCH_CHARS``. The generic layout issue is reported
        upstream (docs/reports 2026-12-12 integration report), not patched in the
        managed framework file.
        """
        view = self.view
        if not view.winfo_exists():
            return
        width = view.winfo_width()
        if width <= 1:
            return
        from tkinter import font as tkfont

        entry, hint, title = view.search_entry, view._search_placeholder, view.title_label
        tokens = self.context.tokens
        char_px = max(1, tkfont.Font(root=view, font=entry.cget("font")).measure("0"))
        fixed = (title.winfo_reqwidth() + hint.winfo_reqwidth() + 2 * tokens.grid_margin
                 + 2 * tokens.gap_compact + 16)
        chars = max(MIN_SEARCH_CHARS, min(DEFAULT_SEARCH_CHARS, (width - fixed) // char_px))
        if int(entry.cget("width")) != chars:
            entry.configure(width=chars)

    # -- renderers ---------------------------------------------------------
    def _renderers(self) -> dict[str, Callable]:
        """Choice lists above ``DROPDOWN_ABOVE`` entries use the app's labelled dropdown.

        The built-in control shows raw ids in an OptionMenu above four entries and
        radio rows that clip in a narrow card at four entries.
        """
        return {key: self._dropdown for key in SETTING_KEYS
                if self.registry.get(key).kind == "choice" and len(self.registry.get(key).choices) > DROPDOWN_ABOVE}

    def _dropdown(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft, view: SettingsView) -> tk.Misc:
        language = view.language.split("-")[0]
        names = (setting.choice_labels or {}).get(language) or (setting.choice_labels or {}).get("en") or {}
        var = tk.StringVar(master=parent, value=draft.value(setting.key))
        widget = GlideDropdown(parent, var, [(c, names.get(c, c)) for c in setting.choices], self.app.theme,
                               corner_radius=8, scale_choice=self.app.settings.font_scale_choice,
                               weight_choice=self.app.settings.font_weight_choice, width=260,
                               on_change=lambda value, key=setting.key: draft.set(key, value))
        widget.variable = var  # type: ignore[attr-defined]
        return widget

    # -- actions -------------------------------------------------------------
    def _save(self, values: dict[str, Any]) -> None:
        changes = save_values(self.app, self.before, values)
        self.before = dict(values)
        if not self.dialog.winfo_exists():
            return
        if "locale" in changes:
            self.view.set_language(self.app.t.locale)
            self._adopt_scroll_router()
            self._fit_header()
        if changes:
            self.dialog.configure(bg=self.app.theme.window)
            from .glide_views import bento_context

            self.context = bento_context(self.app, self.dialog)
            self.view.update_theme(self.context)
            self._adopt_scroll_router()
            self._fit_header()

    def open(self, category: str | None = None) -> None:
        if category:
            self.view.select(category)
        self.dialog.deiconify()
        self.dialog.lift()
        self.view.focus_set()

    def close(self) -> None:
        if self.dialog.winfo_exists():
            self.dialog.destroy()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.dialog and getattr(self.app, "settings_window", None) is self:
            self.app.settings_window = None
