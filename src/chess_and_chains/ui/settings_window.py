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
* transactional live preview: every appearance value of the draft is shown at once
  (``ChessApp.apply_appearance(..., persist=False)``, coalesced), nothing is stored
  before "Save"; "Discard", closing and Escape return to the stored state
  (``ChessApp.revert_appearance_preview``). The app keeps the stored state of every
  previewed key, so a later "Save" also writes values that are already visible and
  no other save writes a preview value (``ChessApp._store_settings``);
* one scroll router per window: the content canvas is registered with the
  window's ``glide_shell.workspaces.ScrollRouter`` (again after every rebuild
  of the view), and the view's own ``bind_all`` wheel fallback is never registered (its hooks are
  no-ops), so a wheel turn is handled exactly once, no global binding is created
  and no foreign global binding is ever removed.

SPDX-License-Identifier: MPL-2.0
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import tkinter as tk
from typing import TYPE_CHECKING, Any, Callable

from glide_bento.license_view import license_pages
from glide_bento.settings_view import SettingsView, product_pages
from glide_shell import licensing, modal_session, software_catalog
from glide_shell import settings_registry as sr
from glide_shell.software_catalog import AppInfo
from glide_shell.workspaces import ScrollRouter

from ..i18n import Translator
from .appearance_preview import PiecePreview, ThemePreview
from .dialogs import place_dialog
from .dropdown import GlideDropdown
from .theme import (
    ACCENT_CHOICES,
    BACKGROUND_CHOICES,
    FONT_SCALE_CHOICES,
    FONT_WEIGHT_CHOICES,
    RADIUS_CHOICES,
    THEME_OPTIONS,
    resolve_theme,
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

# Settings shown in the window, in category order. Keys are storage.settings.Settings fields.
APPEARANCE_KEYS = ("theme_id", "accent_choice", "background_choice", "radius_choice")
BOARD_KEYS = ("board_design_choice", "board_perspective", "piece_set")
DISPLAY_KEYS = ("font_scale_choice", "font_weight_choice", "animations_enabled")
NAVIGATION_KEYS = ("nav_sidebar_state", "hints_visible")
SETTING_KEYS = ("locale",) + APPEARANCE_KEYS + BOARD_KEYS + DISPLAY_KEYS + NAVIGATION_KEYS
# Everything but the navigation state is shown live; the navigation state is applied by "Save".
PREVIEW_KEYS = tuple(key for key in SETTING_KEYS if key != "nav_sidebar_state")
# Changing one of these re-themes the settings window itself.
THEME_KEYS = frozenset({"theme_id", "accent_choice", "background_choice", "radius_choice",
                        "font_scale_choice", "font_weight_choice", "locale"})
ENGINE_KEY = "engine_settings"  # action row (opens the engine dialog); holds no value
PREVIEW_DELAY_MS = 60

_TEXTS: dict[str, dict[str, str]] = {
    "engine_button": {"de": "Engine-Einstellungen…", "en": "Engine settings…"},
    "save_failed": {"de": "Die Einstellungen konnten nicht gespeichert werden.",
                    "en": "The settings could not be saved."},
    "preview_failed": {"de": "Die Vorschau konnte nicht angewendet werden.",
                       "en": "The preview could not be applied."},
}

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
    ENGINE_KEY: {"de": "Schach-Engine", "en": "Chess engine"},
}
_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "board_perspective": {
        "de": "3D nur mit dem Marmorbrett.",
        "en": "3D only with the marble board.",
    },
    ENGINE_KEY: {
        "de": "Engine wählen und prüfen.",
        "en": "Choose and test an engine.",
    },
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
    ("interaction", "engine", {"de": "Schach-Engine", "en": "Chess engine"}),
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
    settings.append(sr.Setting(ENGINE_KEY, "str", "", "engine", _LABELS[ENGINE_KEY]["en"], category="interaction",
                               order=len(SETTING_KEYS), labels=_LABELS[ENGINE_KEY],
                               descriptions=_DESCRIPTIONS[ENGINE_KEY]))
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
    """Write changed values through the existing host paths. Returns the applied changes.

    ``before`` is the *stored* state, not the visible one: a value that a live preview
    already shows is still written when it differs from ``before``. A failure leaves no
    half-saved state: if the navigation state cannot be stored after the appearance was,
    the appearance is restored to ``before`` and the error is raised.
    """
    changes = {key: values[key] for key in SETTING_KEYS if values.get(key) != before.get(key)}
    nav = changes.pop("nav_sidebar_state", None)
    appearance = dict(changes)
    if appearance:
        app.apply_appearance(**appearance, persist=True)
    if nav is not None:
        try:
            app.set_nav_state(nav)
        except Exception:
            restore = {key: before[key] for key in appearance if key in before}
            if restore:
                try:
                    app.apply_appearance(**restore, persist=True)
                except Exception:  # noqa: BLE001 - the original failure is the one to report
                    pass
            raise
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
        self.closed = False
        self._preview_job: str | None = None
        self.preview_runs = 0
        self.entitlements = entitlements or licensing.Entitlements(PRODUCT_ID, PREMIUM_FEATURES)
        self.registry = build_registry(has_custom_board=app._custom_board_artwork is not None)
        self.before = current_values(app, self.registry)  # the stored state
        self.draft = sr.SettingsDraft(self.registry, self.before)
        t = app.t
        self.dialog = modal_session.create_dialog(app.root, t("header.settings"), background=app.theme.window,
                                                  transient=True, withdrawn=True)
        place_dialog(self.dialog, app.root, (980, 680))
        self.dialog.minsize(560, 460)
        self.context = bento_context(app, self.dialog)
        self.view = SettingsView(
            self.dialog, self.context, self.registry, self.draft, language=t.locale,
            title=t("header.settings"), pages=build_pages(app, self.entitlements, on_link=on_link or open_new_tab),
            renderers=self._renderers(), on_save=self._save, on_close=self.close,
        )
        self._stop_draft = self.draft.subscribe(self._on_draft)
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
        # The framework view binds app-wide on pointer entry (``_wheel_on``) and calls
        # ``unbind_all`` on every rebuild, pointer exit and destroy (``_wheel_off``).
        # Both are application-wide: ownership of a global binding cannot be told
        # apart reliably, so the view never registers one and never removes one. The
        # host replaces the two instance hooks (no framework file is edited); the
        # ScrollRouter of this toplevel is the only wheel handler.
        view._wheel_on = self._no_global_wheel  # type: ignore[method-assign]
        view._wheel_off = self._no_global_wheel  # type: ignore[method-assign]

    @staticmethod
    def _no_global_wheel(_event: tk.Event | None = None) -> None:
        """Neither bind nor unbind an app-wide wheel binding (S01)."""
        return None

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
        """Host controls: labelled dropdowns, preview rows and the engine entry.

        The built-in control shows raw ids in an OptionMenu above four entries and
        radio rows that clip in a narrow card at four entries.
        """
        renderers: dict[str, Callable] = {
            key: self._dropdown for key in SETTING_KEYS
            if self.registry.get(key).kind == "choice" and len(self.registry.get(key).choices) > DROPDOWN_ABOVE
        }
        # The design follows the draft when the host corrects it (marble artwork unavailable),
        # which the built-in radio control would not show.
        renderers["board_design_choice"] = self._dropdown
        renderers["theme_id"] = self._theme_row
        renderers["piece_set"] = self._piece_set_row
        renderers["board_perspective"] = self._perspective_row
        renderers[ENGINE_KEY] = self._engine_row
        return renderers

    def _make_dropdown(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft,
                       view: SettingsView) -> GlideDropdown:
        language = view.language.split("-")[0]
        names = (setting.choice_labels or {}).get(language) or (setting.choice_labels or {}).get("en") or {}
        var = tk.StringVar(master=parent, value=draft.value(setting.key))
        widget = GlideDropdown(parent, var, [(c, names.get(c, c)) for c in setting.choices], self.app.theme,
                               corner_radius=8, scale_choice=self.app.settings.font_scale_choice,
                               weight_choice=self.app.settings.font_weight_choice, width=220,
                               on_change=lambda value, key=setting.key: draft.set(key, value))
        widget.variable = var  # type: ignore[attr-defined]
        self._follow_draft(widget, (setting.key,), lambda: var.set(draft.value(setting.key)))
        return widget

    def _dropdown(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft, view: SettingsView) -> tk.Misc:
        return self._make_dropdown(parent, setting, draft, view)

    def _follow_draft(self, widget: tk.Misc, keys: tuple[str, ...], refresh: Callable[[], None]) -> None:
        """Refresh ``widget`` when one of ``keys`` changes in the draft; unsubscribe on destroy."""
        def on_change(key: str) -> None:
            if key in keys and widget.winfo_exists():
                refresh()

        stop = self.draft.subscribe(on_change)
        widget.bind("<Destroy>", lambda e: stop() if e.widget is widget else None, add="+")

    def _row_font(self, view: SettingsView):
        return view._f(view.context.tokens.font_size_caption)

    def _theme_row(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft, view: SettingsView) -> tk.Misc:
        """Theme dropdown; below it the colour roles and the signet of the chosen combination."""
        fill = parent.cget("bg")
        dropdown = self._make_dropdown(parent, setting, draft, view)
        dropdown.pack(fill="x", anchor="w")
        preview = ThemePreview(parent, self._draft_palette(parent), background=fill,
                               text=view._c("text_muted"), caption_font=self._row_font(view), language=view.language)
        preview.pack(fill="x", anchor="w", pady=(8, 0))
        dropdown.preview = preview  # type: ignore[attr-defined]
        self._follow_draft(preview, ("theme_id", "accent_choice", "background_choice"),
                           lambda: preview.set_palette(self._draft_palette(preview)))
        return dropdown

    def _draft_palette(self, master: tk.Misc):
        values = self.draft.values()
        return resolve_theme(values["theme_id"], master, accent=values["accent_choice"],
                             background=values["background_choice"])

    def _piece_set_row(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft,
                       view: SettingsView) -> tk.Misc:
        """Piece-set dropdown; below it six pieces on the board colours of the chosen theme."""
        fill = parent.cget("bg")
        dropdown = self._make_dropdown(parent, setting, draft, view)
        dropdown.pack(fill="x", anchor="w")
        preview = PiecePreview(parent, self._draft_palette(parent), draft.value("piece_set"), background=fill)
        preview.pack(anchor="w", pady=(8, 0))
        dropdown.preview = preview  # type: ignore[attr-defined]
        self._follow_draft(preview, ("piece_set",), lambda: preview.set_piece_set(draft.value("piece_set")))
        self._follow_draft(preview, ("theme_id", "accent_choice", "background_choice"),
                           lambda: preview.set_palette(self._draft_palette(preview)))
        return dropdown

    def _perspective_row(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft,
                         view: SettingsView) -> tk.Misc:
        """Perspective dropdown; only the marble board offers the spatial view."""
        dropdown = self._make_dropdown(parent, setting, draft, view)

        def sync() -> None:
            dropdown.set_state("normal" if draft.value("board_design_choice") == "marble" else "disabled")

        sync()
        self._follow_draft(dropdown, ("board_design_choice",), sync)
        return dropdown

    def _engine_row(self, parent: tk.Misc, setting: sr.Setting, draft: sr.SettingsDraft,
                    view: SettingsView) -> tk.Misc:
        language = view.language.split("-")[0]
        button = view.context.make_button(parent, _TEXTS["engine_button"].get(language, _TEXTS["engine_button"]["en"]),
                                          self._open_engine, "button_bg")
        button.pack(anchor="w")
        return button

    def _open_engine(self) -> None:
        self.app._open_engine_dialog()

    # -- live preview ----------------------------------------------------------
    def _on_draft(self, key: str) -> None:
        """Keep dependent values valid and schedule one preview run for a burst of edits."""
        if self.closed:
            return
        if key == "board_design_choice" and self.draft.value(key) != "marble" \
                and self.draft.value("board_perspective") != "2d":
            self.draft.set("board_perspective", "2d")  # the spatial view needs the marble board
        if key in PREVIEW_KEYS and self._preview_job is None and self.dialog.winfo_exists():
            self._preview_job = self.dialog.after(PREVIEW_DELAY_MS, self._run_preview)

    def _run_preview(self) -> None:
        self._preview_job = None
        if not self.closed and self.dialog.winfo_exists():
            self.flush_preview()

    def flush_preview(self) -> dict[str, Any]:
        """Show the draft now (also what "Discard" and "Defaults" produced). Returns what changed."""
        self._cancel_preview_job()
        if self.closed or not self.dialog.winfo_exists():
            return {}
        shown = current_values(self.app, self.registry)
        errors = self.draft.errors
        wanted = {key: self.draft.value(key) for key in PREVIEW_KEYS
                  if key not in errors and self.draft.value(key) != shown[key]}
        if not wanted:
            return {}
        self.preview_runs += 1
        try:
            self.app.apply_appearance(**wanted, persist=False)
        except (ValueError, tk.TclError, OSError):
            self.view._update_status(self._text("preview_failed"))
            return {}
        self._settle_preview(wanted)
        return wanted

    def _settle_preview(self, wanted: dict[str, Any]) -> None:
        """Show what actually became effective (e.g. marble unavailable) and re-theme the window."""
        shown = current_values(self.app, self.registry)
        if any(shown[key] != value for key, value in wanted.items() if key in ("board_design_choice",
                                                                                "board_perspective")):
            for key in ("board_design_choice", "board_perspective"):
                self.draft.set(key, shown[key])
            self.view._update_status(self.app.t("board.marble_unavailable"))
        if THEME_KEYS & set(wanted):
            self._retheme(language="locale" in wanted)

    def _retheme(self, *, language: bool = False) -> None:
        """Rebuild the view with the effective theme, keeping scroll position and focus."""
        from .glide_views import bento_context

        view = self.view
        if self.closed or not view.winfo_exists():
            return
        top = view.canvas.yview()[0]
        focused = self._focused_key()
        self.dialog.configure(bg=self.app.theme.window)
        self.context = bento_context(self.app, self.dialog)
        if language:
            view.context = self.context
            view._title = self.app.t("header.settings")
            self.dialog.title(self.app.t("header.settings"))
            view.set_language(self.app.t.locale)
        else:
            view.update_theme(self.context)
        self._adopt_scroll_router()
        self._fit_header()
        self.dialog.update_idletasks()
        view.canvas.yview_moveto(top)
        control = view.controls.get(focused) if focused else None
        if control is not None:
            for widget in (control, *control.winfo_children()):
                if str(widget.cget("takefocus")) not in ("0", ""):
                    widget.focus_set()
                    break

    def _focused_key(self) -> str | None:
        try:
            focus = self.dialog.focus_get()
        except (KeyError, tk.TclError):
            return None
        if focus is None:
            return None
        path = str(focus)
        for key, control in self.view.controls.items():
            if path == str(control) or path.startswith(str(control) + "."):
                return key
        return None

    def _cancel_preview_job(self) -> None:
        job, self._preview_job = self._preview_job, None
        if job is not None:
            try:
                self.dialog.after_cancel(job)
            except tk.TclError:
                pass

    def _text(self, key: str) -> str:
        return _TEXTS[key].get(self.app.t.locale, _TEXTS[key]["en"])

    # -- actions -------------------------------------------------------------
    def _save(self, values: dict[str, Any]) -> None:
        self._cancel_preview_job()
        try:
            changes = save_values(self.app, self.before, values)
        except (OSError, ValueError) as error:
            raise RuntimeError(f"{self._text('save_failed')} ({error})") from error
        self.before = {key: values.get(key, self.before.get(key)) for key in SETTING_KEYS}
        if not self.dialog.winfo_exists():
            return
        if THEME_KEYS & set(changes):
            self._retheme(language="locale" in changes)

    def open(self, category: str | None = None) -> None:
        if category:
            self.view.select(category)
        self.dialog.deiconify()
        self.dialog.lift()
        self.view.focus_set()

    def close(self) -> None:
        """Close without saving: every unsaved preview value returns to the stored state."""
        if self.closed:
            return
        self.closed = True
        self._cancel_preview_job()
        if self.dialog.winfo_exists():
            self._release()
            self.dialog.destroy()

    def _release(self) -> None:
        stop, self._stop_draft = self._stop_draft, None
        if stop is not None:
            stop()
        if not getattr(self.app, "_closed", False):
            try:
                self.app.revert_appearance_preview()
            except tk.TclError:
                pass

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is not self.dialog:
            return
        self.closed = True
        self._cancel_preview_job()
        if self._stop_draft is not None:
            self._release()
        if getattr(self.app, "settings_window", None) is self:
            self.app.settings_window = None
