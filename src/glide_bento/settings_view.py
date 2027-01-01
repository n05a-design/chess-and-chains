# SPDX-License-Identifier: MPL-2.0
"""Bento settings view: categorised settings with Bento cards (Bento 0.6.0, G1).

One shared settings surface for every Glide host. The view renders what the
host registered in `glide_shell.settings_registry`; it owns no setting, no
storage and no product logic.

Anatomy (DESIGN_RICHTLINIEN §Einstellungen):

1. header – title, local search, unsaved-changes state;
2. category navigation – main block on top, footer block (licence, about,
   more projects) pinned to the bottom so it is always reachable;
3. content area – only this area changes when a category is selected; it
   scrolls on small windows;
4. Bento cards – one card per registered group (`SettingsCard`), laid out by
   `BentoGrid` (one column narrow, two columns wide);
5. action bar – restore defaults (current category), discard, save, close.

Edits go into a `SettingsDraft`; switching categories never loses them. Only
"Save" calls the host's `on_save(values)` (host storage, unchanged
semantics). Categories the host fills itself (about, ecosystem, licence) are
passed as `pages={id: factory(parent, context, language)}`.

Public interface:

- `SettingsView(master, context, registry, draft, *, language="en",
  title=None, pages=None, renderers=None, on_save=None, on_close=None,
  initial=None, texts=None, is_entitled=None, nav_width=208,
  card_actions=None, on_validate=None, on_saved=None, modal=False)`
  - `select(category_id=None)`, `active`, `step(delta)`, `save()`,
    `discard()`, `restore_defaults()`, `focus_search()`, `search(text)`,
    `focus_setting(key)`, `set_language(language)`, `update_theme(context)`,
    `nav_items`, `content`, `controls` (key -> widget of the shown category).
  - `renderers={key: fn(parent, setting, draft, view) -> widget}` replaces the
    built-in control of one setting (host-specific editors, e.g. a colour
    picker); the function writes through `draft.set`.
  - card_actions maps (category, card) to labelled host callbacks. on_validate
    returns an invalid field key before storage, on_saved receives whether a
    write was needed, and modal presents Close as the single cancellation path.
  - `is_entitled(feature_id) -> bool` (G3 hook). Without it, nothing is
    locked. A locked setting stays visible and readable but is not editable;
    the protected *action* must check the entitlement again.
- `product_pages(catalog, current_id, app_info=None, *, on_link=None,
  about=None, ecosystem=None)` (0.7.0, G2) -> `{"about": factory,
  "ecosystem": factory}` for `pages=`. "About this app" is
  `marketing.ProductAboutView` without the family section (no duplicate),
  "More projects" is `marketing.PortfolioView` with every catalogued product
  and the current app marked. Offline: the catalog is local, links open only
  through `on_link` after a click. `about`/`ecosystem` pass extra keyword
  arguments (e.g. `credits`, `extra_links`, `components`, `license_text`).
- `INFO_CATEGORIES` – ids a native About/Info command should open.
- `default_texts(language)`, `TEXTS`.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from glide_shell import color_roles, custom_controls
from glide_shell.custom_controls import (
    GlideCheckbutton,
    GlideRadiobutton,
    ThemedAutoScrollbar,
    margin_scrollbar_geometry,
)
from glide_shell.settings_registry import SettingsNavigation
from glide_shell.controls import SidebarSurface, padded_entry
from glide_shell.text_fit import follow_width
from glide_shell.workspaces import ScrollRouter

from .card import BentoCard
from .components import ButtonRow
from .grid import BentoGrid
from .specs import BentoCardSpec, BentoGridSpec

TEXTS = {
    "de": {
        "title": "Einstellungen", "search": "Einstellungen durchsuchen", "save": "Speichern",
        "discard": "Verwerfen", "defaults": "Standard wiederherstellen", "close": "Schließen",
        "unsaved": "Ungespeicherte Änderungen", "saved": "Gespeichert", "no_changes": "Keine Änderungen",
        "no_results": "Keine passende Einstellung", "results": "Suchergebnisse", "premium": "Lizenz nötig",
        "invalid_number": "Bitte eine Zahl eingeben", "save_failed": "Nicht gespeichert",
        "nav": "Kategorien", "empty": "In dieser Kategorie gibt es keine Einstellungen.",
    },
    "en": {
        "title": "Settings", "search": "Search settings", "save": "Save",
        "discard": "Discard", "defaults": "Restore defaults", "close": "Close",
        "unsaved": "Unsaved changes", "saved": "Saved", "no_changes": "No changes",
        "no_results": "No matching setting", "results": "Search results", "premium": "Licence required",
        "invalid_number": "Please enter a number", "save_failed": "Not saved",
        "nav": "Categories", "empty": "This category has no settings.",
    },
}


INFO_CATEGORIES = ("about", "ecosystem")


def product_pages(catalog, current_id, app_info=None, *, on_link=None, about=None, ecosystem=None):
    """Page factories for the footer categories "about" and "ecosystem" (G2)."""
    from .marketing import PortfolioView, ProductAboutView

    about_options = dict(about or {})
    ecosystem_options = dict(ecosystem or {})

    def about_page(parent, context, language):
        return ProductAboutView(parent, context, catalog, current_id=current_id, app_info=app_info,
                                language=language, on_link=on_link, include_family=False, **about_options)

    def ecosystem_page(parent, context, language):
        options = {"include_current": True, "grid_margin": 0, **ecosystem_options}
        return PortfolioView(parent, context, catalog, current_id=current_id, language=language,
                             on_link=on_link, **options)

    pages = {"about": about_page}
    # No catalogue, no category: an empty "More projects" entry would be a dead end.
    if catalog is not None and catalog.products():
        pages["ecosystem"] = ecosystem_page
    return pages


def default_texts(language="en"):
    code = (language or "en").split("-")[0]
    return dict(TEXTS.get(code, TEXTS["en"]))


class _SettingsCategoryRow(tk.Canvas):
    """A selection row, not a command button: wrapped caption and bounded focus."""

    def __init__(self, master, context, text):
        self.context = context
        tokens = context.tokens
        self._text = text
        self._font = context.resolve_font(tokens.font_size_small)
        self._wraplength = 0
        self._justify = "left"
        self._fill = context.resolve_color("card_bg")
        self._ink = context.resolve_color("text_secondary")
        self._focus_color = context.resolve_color("focus", context.resolve_color("ui_accent", context.resolve_color("accent")))
        self._focused = False
        self._text_pad = 12
        self._vertical_pad = 7
        self._radius = min(tokens.button_radius, tokens.card_radius)
        font = tkfont.Font(root=master, font=self._font)
        height = max(28, font.metrics("linespace") + 2 * self._vertical_pad + 4)
        super().__init__(master, width=1, height=height, bg=self._fill, bd=0,
                         highlightthickness=0, cursor="hand2", takefocus=True)
        self.bind("<Configure>", self._redraw, add="+")
        self.bind("<FocusIn>", lambda _e: self._set_focus(True), add="+")
        self.bind("<FocusOut>", lambda _e: self._set_focus(False), add="+")

    def cget(self, key):
        if key == "text":
            return self._text
        if key == "font":
            return self._font
        if key == "wraplength":
            return self._wraplength
        if key in ("bg", "background", "highlightbackground"):
            return self._fill
        if key in ("fg", "foreground"):
            return self._ink
        return super().cget(key)

    def configure(self, cnf=None, **kw):
        if cnf is None and not kw:
            return super().configure()
        if isinstance(cnf, str) and not kw:
            return super().configure(cnf)
        options = dict(cnf or {}, **kw)
        changed = False
        for key, attr in (("text", "_text"), ("font", "_font"), ("wraplength", "_wraplength"),
                          ("justify", "_justify"), ("bg", "_fill"), ("background", "_fill"),
                          ("fg", "_ink"), ("foreground", "_ink")):
            if key in options:
                value = options.pop(key)
                if key == "wraplength":
                    value = self.winfo_pixels(str(value))
                if value != getattr(self, attr):
                    setattr(self, attr, value)
                    changed = True
        # Native rectangular focus border is replaced by the canvas ring.
        options.pop("highlightbackground", None)
        if options:
            super().configure(**options)
        if changed:
            self._redraw()

    config = configure
    __getitem__ = cget

    def _set_focus(self, focused):
        self._focused = focused
        self._redraw()

    def _redraw(self, _event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 2 or h <= 2:
            return
        self.delete("all")
        # The wrap request is retained for the existing SettingsView contract;
        # the painted text always stays within the actual allocated row width.
        pad = min(self._text_pad + 2, max(1, (w - 4) // 2))
        available = max(1, w - 2 * pad)
        width = min(available, self._wraplength) if self._wraplength > 0 else available
        text = self.create_text(pad, h // 2, anchor="w", text=self._text,
                                font=self._font, fill=self._ink, width=width,
                                justify=self._justify, tags=("category_text",))
        bbox = self.bbox(text)
        if bbox:
            desired = max(28, bbox[3] - bbox[1] + 2 * self._vertical_pad + 4)
            if int(super().cget("height")) != desired:
                super().configure(height=desired)
        main, _ = custom_controls.card_surface_geometry(w, h, self._radius)
        if main is not None:
            points, radius = main
            surface = self.create_polygon(points, smooth=bool(radius), splinesteps=24,
                                          fill=self._fill, outline="", tags=("category_surface",))
            self.tag_lower(surface, text)
        if self._focused and min(w, h) >= 9:
            def as_hex(value):
                return "#" + "".join(f"{v // 257:02x}" for v in self.winfo_rgb(value))
            def ratio(value):
                return color_roles.contrast_ratio(as_hex(value), as_hex(self._fill))
            focus = self._focus_color
            if ratio(focus) < 3:
                focus = max((self._ink, "#000000", "#FFFFFF"), key=ratio)
            inset = 3
            radius = max(0, min(self._radius - inset + 1, (min(w, h) - 1 - 2 * inset) // 2))
            ring = self.create_polygon(custom_controls.rounded_rect_points(
                inset, inset, w - 1 - inset, h - 1 - inset, radius),
                smooth=bool(radius), fill="", outline=focus, width=2, tags=("focus",))
            self.tag_lower(ring, text)


class _RadioFlowFrame(tk.Frame):
    """Left-to-right wrapping container for compact radio option groups (G5)."""

    def __init__(self, master, *, bg, gap_x=8, gap_y=4):
        super().__init__(master, bg=bg, bd=0, highlightthickness=0)
        self._gap_x = max(4, int(gap_x))
        self._gap_y = max(2, int(gap_y))
        self._items = []
        self._pending = None
        self._last_sig = None
        self._last_height = None
        self.bind("<Configure>", self._schedule_arrange, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def add_option(self, widget):
        nat_w = max(1, int(widget.winfo_reqwidth()))
        self._items.append((widget, nat_w))
        self._last_sig = None
        self._schedule_arrange()

    def arrange_now(self):
        self._cancel_pending()
        self._arrange()

    def _cancel_pending(self):
        pending = self._pending
        self._pending = None
        if pending is not None:
            try:
                self.after_cancel(pending)
            except tk.TclError:
                pass

    def _on_destroy(self, event):
        if event.widget is self:
            self._cancel_pending()

    def _schedule_arrange(self, _event=None):
        if self._pending is None and self.winfo_exists():
            self._pending = self.after_idle(self._run_scheduled)

    def _run_scheduled(self):
        self._pending = None
        self._arrange()

    def _arrange(self):
        if not self.winfo_exists() or not self._items:
            return
        available = self.winfo_width()
        if available <= 1:
            try:
                parent_w = self.master.winfo_width()
            except tk.TclError:
                parent_w = 1
            if parent_w > 1:
                available = parent_w
            else:
                available = sum(nat_w for _w, nat_w in self._items) + self._gap_x * max(0, len(self._items) - 1)
        available = max(1, int(available))

        measured = []
        for item, nat_w in self._items:
            if not item.winfo_exists():
                continue
            target_wrap = max(60, available) if nat_w > available else 0
            try:
                cur_wrap = int(float(item.cget("wraplength") or 0))
            except (TypeError, ValueError, tk.TclError):
                cur_wrap = 0
            if cur_wrap != target_wrap:
                item.configure(wraplength=target_wrap)
            # Tk measures the text ink and the control's edge separately.
            # Fit the requested outer width, including native font overhang.
            while target_wrap > 60 and item.winfo_reqwidth() > available:
                target_wrap = max(60, target_wrap - (item.winfo_reqwidth() - available))
                item.configure(wraplength=target_wrap)
            w = min(available, max(1, int(item.winfo_reqwidth())))
            h = max(1, int(item.winfo_reqheight()))
            measured.append((item, w, h))

        if not measured:
            return

        rows = []
        current = []
        used = 0
        for item, w, h in measured:
            if current and used + self._gap_x + w > available:
                rows.append(current)
                current = [(item, w, h)]
                used = w
            else:
                used = (used + self._gap_x + w) if current else w
                current.append((item, w, h))
        if current:
            rows.append(current)

        sig = (available, tuple((w, h) for r in rows for _it, w, h in r))
        if sig == self._last_sig:
            return
        self._last_sig = sig

        y = 0
        for r_idx, r in enumerate(rows):
            row_h = max(h for _it, _w, h in r)
            x = 0
            for item, w, h in r:
                item.place(x=x, y=y + (row_h - h) // 2, width=w, height=h)
                x += w + self._gap_x
            y += row_h + (self._gap_y if r_idx < len(rows) - 1 else 0)

        total_h = max(1, y)
        if total_h != self._last_height:
            self._last_height = total_h
            self.configure(height=total_h)


def _fit_scroll_region(canvas, window):
    """Keep the scrollable extent at least as large as the viewport."""
    bounds = canvas.bbox(window) or (0, 0, 0, 0)
    viewport = max(1, canvas.winfo_height())
    extent = max(viewport, bounds[3])
    canvas.configure(scrollregion=(0, 0, max(1, canvas.winfo_width()), extent))
    if bounds[3] <= viewport:
        canvas.yview_moveto(0.0)


def _bind_scroll_region(canvas, content, window, on_change=None):
    """Coalesce geometry updates, including offscreen child destruction."""
    pending = None
    top = canvas.winfo_toplevel()

    def refresh():
        nonlocal pending
        pending = None
        if canvas.winfo_exists():
            _fit_scroll_region(canvas, window)
            if callable(on_change):
                on_change(*canvas.yview())

    def schedule(_event=None):
        nonlocal pending
        if pending is None and canvas.winfo_exists():
            pending = canvas.after_idle(refresh)

    def resize(event):
        canvas.itemconfigure(window, width=max(1, event.width))
        schedule()

    def removed(event):
        nonlocal pending
        if event.widget is canvas:
            if pending is not None:
                canvas.after_cancel(pending)
                pending = None
            # Tk dispatches a snapshot of the event's bindtag scripts. Removing
            # the toplevel command in an earlier canvas binding leaves that
            # snapshot pointing to a deleted command. Unbind here instead.
            top.unbind("<Destroy>", destroy_id)
        elif str(event.widget).startswith(str(content) + "."):
            schedule()

    content.bind("<Configure>", schedule, add="+")
    content.bind("<Map>", schedule, add="+")
    canvas.bind("<Configure>", resize, add="+")
    destroy_id = top.bind("<Destroy>", removed, add="+")
    schedule()

    def scroll(steps):
        _fit_scroll_region(canvas, window)
        first, last = canvas.yview()
        if (steps < 0 and first > 0) or (steps > 0 and last < 1):
            canvas.yview_scroll(steps, "units")

    return scroll



class SettingsView(tk.Frame):
    """Categorised settings surface; see module docstring."""

    def __init__(self, master, context, registry, draft, *, language="en", title=None, pages=None, renderers=None,
                 on_save=None, on_close=None, initial=None, texts=None, is_entitled=None, nav_width=208,
                 card_actions=None, on_validate=None, on_saved=None, modal=False):
        self.context = context
        self.registry = registry
        self.draft = draft
        self.language = language
        self.pages = dict(pages or {})
        self.renderers = dict(renderers or {})
        self.on_save = on_save
        self.on_close = on_close
        self.card_actions = dict(card_actions or {})
        self.on_validate = on_validate
        self.on_saved = on_saved
        self.modal = modal
        self.is_entitled = is_entitled
        self.nav_width = nav_width
        self._texts_override = dict(texts or {})
        self.texts = {**default_texts(language), **self._texts_override}
        self._title = title
        super().__init__(master, bg=self._c("canvas_bg"), bd=0, highlightthickness=0)
        self.nav_items = {}
        self.controls = {}
        self._errors = {}
        self._search_mode = False
        self._status_text = ""
        self.navigation = SettingsNavigation(self._category_ids() or ["general"], initial)
        self._stop_draft = draft.subscribe(self._draft_changed)
        self.bind("<Destroy>", self._on_destroy, add="+")
        self._build()
        self.select(self.navigation.active)

    # -- helpers ---------------------------------------------------------
    def _c(self, role, fallback=None):
        # Prefer the host's actual selection and field roles, not its fixed palette accent.
        roles = {"focus": ("focus", "ui_accent", "selection"),
                 "selection": ("selection", "ui_accent", "accent"),
                 "selection_text": ("selection_text", "on_accent"),
                 "input_border": ("input_border", "line"),
                 "warning": ("warning", "due_today"), "danger": ("danger", "delete")}
        for candidate in roles.get(role, (role,)):
            if candidate in self.context.theme:
                return self.context.theme[candidate]
        if role == "selection":
            return self.context.resolve_color("accent", fallback)
        if role == "input_border":
            return self.context.resolve_color("line", fallback)
        return self.context.resolve_color(role, fallback)

    def _f(self, size, weight="normal"):
        return self.context.resolve_font(size, weight)

    def _t(self, key):
        return self.texts.get(key, key)

    def _category_ids(self):
        return [c.id for c in self.registry.categories(self.draft.values(), pages=self.pages)]

    @property
    def active(self):
        return self.navigation.active

    def _trailing_margin(self):
        """Effective outer right margin ensuring the scrollbar lane never overlaps cards."""
        margin = max(0, int(self.context.tokens.grid_margin))
        preferred = getattr(getattr(self, "scrollbar", None), "bar_width", 14)
        _bar_w, _offset, extra_inset = margin_scrollbar_geometry(margin, preferred_width=preferred)
        return margin + extra_inset

    # -- build -----------------------------------------------------------
    def _build(self):
        tokens = self.context.tokens
        right_margin = self._trailing_margin()
        bg = self._c("canvas_bg")
        self.header_card = BentoCard(self, self.context, key="settings.header", fill_key="card_bg")
        self.header_card.pack(side="top", fill="x", padx=right_margin,
                              pady=(tokens.grid_margin, tokens.gap_compact))
        self.header = self.header_card.body
        fill = self.header_card.fill_color
        self.title_label = tk.Label(self.header, text=self._title or self._t("title"), bg=fill, fg=self._c("text_primary"),
                                    font=self._f(tokens.font_size_headline, "bold"), anchor="w")
        self.title_label.pack(side="top", fill="x")
        self.search_var = tk.StringVar(master=self)
        search = self._search_row = tk.Frame(self.header, bg=fill)
        search.columnconfigure(1, weight=1)
        search.pack(fill="x", pady=(tokens.gap_compact, 0))
        self.search_entry = padded_entry(search, textvariable=self.search_var, width=28, relief="flat",
                                     bg=self._c("input", self._c("card_bg")), fg=self._c("text_primary"),
                                     insertbackground=self._c("text_primary"), highlightthickness=1,
                                     highlightbackground=self._c("input_border"), highlightcolor=self._c("focus"),
                                     font=self._f(tokens.font_size_body))
        self.search_entry.field_frame.grid(row=0, column=1, sticky="ew")
        self._search_placeholder = tk.Label(search, text=self._t("search"), bg=fill, fg=self._c("text_muted"), anchor="w",
                                            font=self._f(tokens.font_size_caption))
        self._search_placeholder.grid(row=0, column=0, sticky="ew", padx=(0, tokens.gap_compact))
        self._search_placeholder.configure(justify="left")
        self._search_trace = self.search_var.trace_add("write", lambda *_a: self.search(self.search_var.get()))
        self.search_entry.bind("<Escape>", self._clear_search)
        self.search_entry.bind("<Return>", self._search_enter)
        self.search_entry.bind("<Down>", self._search_enter)

        self.actions_card = BentoCard(self, self.context, key="settings.actions", fill_key="card_bg")
        self.actions_card.pack(side="bottom", fill="x", padx=right_margin,
                               pady=(tokens.gap_compact, tokens.grid_margin))
        self.actions = self.actions_card.body
        action_fill = self.actions_card.fill_color
        self.status_label = tk.Label(self.actions, text="", bg=action_fill, fg=self._c("text_muted"),
                                     font=self._f(tokens.font_size_small), anchor="w")
        self._wrap(self.status_label)
        buttons = self.action_buttons = tk.Frame(self.actions, bg=action_fill)
        buttons.pack(side="top", fill="x")
        self.save_button = self.context.make_button(buttons, self._t("save"), self.save, "accent")
        row = [self.save_button]
        self.discard_button = self.context.make_button(buttons, self._t("discard"), self.discard, "button_bg")
        if not self.modal:
            row.append(self.discard_button)
        self.defaults_button = self.context.make_button(buttons, self._t("defaults"), self.restore_defaults,
                                                        "button_bg")
        row.append(self.defaults_button)
        if self.on_close is not None:
            self.close_button = self.context.make_button(buttons, self._t("close"), self.on_close, "button_bg")
        ButtonRow(buttons, row, getattr(self, "close_button", None), gap=tokens.gap_compact)

        body = tk.Frame(self, bg=bg)
        body.pack(side="top", fill="both", expand=True, padx=(right_margin, 0))
        self.nav = SidebarSurface(body, background=bg, fill=self._c("card_bg"),
                                  outline=self._c("card_border"), radius=tokens.card_radius, width=self.nav_width,
                                  border_width=tokens.border_width, minimum_pad_y=tokens.gap_compact,
                                  shadow=self.context.theme.get("card_shadow") or
                                  (self.context.glass_shadow if self.context.glass_mode else None))
        self.nav.pack(side="left", fill="y")
        self.nav.pack_propagate(False)
        nav_fill = self._c("card_bg")
        self.nav_footer = tk.Frame(self.nav, bg=nav_fill)
        self.nav_footer.pack(side="bottom", fill="x")
        self.nav_canvas = tk.Canvas(self.nav, bg=nav_fill, width=1, height=1, bd=0, highlightthickness=0)
        self.nav_canvas.pack(fill="both", expand=True)
        self.nav_main = tk.Frame(self.nav_canvas, bg=nav_fill)
        nav_window = self.nav_canvas.create_window(0, 0, window=self.nav_main, anchor="nw")
        nav_scroll = _bind_scroll_region(self.nav_canvas, self.nav_main, nav_window)
        ScrollRouter.for_widget(self.nav_canvas).register(self.nav_canvas, scroll=nav_scroll)
        body.bind("<Configure>", lambda event: self._resize_navigation(event.width))
        self._build_nav()

        holder = tk.Frame(body, bg=bg)
        holder.pack(side="left", fill="both", expand=True, padx=(tokens.gap_relaxed, 0))
        self._applied_extra_inset = 0
        self.canvas = tk.Canvas(holder, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ThemedAutoScrollbar(holder, bg, bg, self._c("line"), self._c("text_muted"))
        self.scrollbar.set_command(self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._sync_scrollbar)
        self.canvas.pack(side="left", fill="both", expand=True)
        for seq, delta in (("<Prior>", -1), ("<Next>", 1)):
            self.canvas.bind(seq, lambda _e, d=delta: (self.canvas.yview_scroll(d, "pages"), "break")[1], add="+")
        self.canvas.bind("<Home>", lambda _e: (self.canvas.yview_moveto(0.0), "break")[1], add="+")
        self.canvas.bind("<End>", lambda _e: (self.canvas.yview_moveto(1.0), "break")[1], add="+")
        self.content = tk.Frame(self.canvas, bg=bg)
        self._content_window = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        content_scroll = _bind_scroll_region(self.canvas, self.content, self._content_window,
                                             on_change=self._sync_scrollbar)
        ScrollRouter.for_widget(self.canvas).register(self.canvas, scroll=content_scroll)

    def _sync_scrollbar(self, first, last):
        self.scrollbar.set(first, last)
        inset = custom_controls.widget_focus_inset(self.canvas)
        _bar_w, _right_off, extra_inset = self.scrollbar.place_in_margin(
            self.context.tokens.grid_margin,
            visible=self.scrollbar.is_scrollable(),
            inset=inset,
        )
        # Reserve the lane symmetrically at build time, even while the bar is hidden.
        # Applying extra_inset to the canvas again would change the viewport width.
        self._applied_extra_inset = extra_inset

    @staticmethod
    def _wrap(label, reserve=8):
        label.configure(justify="left")
        follow_width(label, margin=reserve)

    def _resize_navigation(self, available):
        width = min(self._wanted_nav_width, max(self.nav_width, int(available * 0.42)))
        if self.nav.winfo_pixels(str(self.nav.cget("width"))) != width:
            self.nav.configure(width=width)
        # Both cards already carry the same horizontal inset.
        tokens = self.context.tokens
        axis = width + tokens.gap_relaxed
        self._search_row.columnconfigure(0, minsize=axis)
        wrap = max(1, axis - 2 * tokens.gap_compact)
        self._search_placeholder.configure(wraplength=wrap)

    def _reveal_category(self, item):
        if item.master is not self.nav_main:
            return
        top = item.winfo_y()
        bottom = top + item.winfo_height()
        offset = self.nav_canvas.canvasy(0)
        viewport = self.nav_canvas.winfo_height()
        content = max(1, self.nav_main.winfo_height())
        if top < offset:
            self.nav_canvas.yview_moveto(top / content)
        elif bottom > offset + viewport:
            self.nav_canvas.yview_moveto((bottom - viewport) / content)

    def _build_nav(self):
        for frame in (self.nav_main, self.nav_footer):
            for child in frame.winfo_children():
                child.destroy()
        self.nav_items = {}
        values = self.draft.values()
        categories = self.registry.categories(values, pages=self.pages)
        tokens = self.context.tokens
        footer = [c for c in categories if c.section == "footer"]
        if footer:
            tk.Frame(self.nav_footer, bg=self._c("line"), height=1).pack(fill="x", padx=12, pady=(0, tokens.gap_compact))
        for category in categories:
            parent = self.nav_footer if category.section == "footer" else self.nav_main
            label = self.registry.label(category, self.language)
            symbol = self.context.resolve_icon(category.symbol) if category.symbol else ""
            text = f"{symbol}  {label}" if symbol and symbol != category.symbol else label
            item = _SettingsCategoryRow(parent, self.context, text)
            item.pack(fill="x", padx=4, pady=1)
            self._wrap(item, reserve=30)
            item.category_id = category.id
            item.accessible_label = category.accessible_label or label
            for seq in ("<Button-1>", "<Return>", "<space>"):
                item.bind(seq, lambda _e, cid=category.id: (self.select(cid), "break")[1])
            item.bind("<Up>", lambda _e: self._step_focus(-1))
            item.bind("<Down>", lambda _e: self._step_focus(1))
            item.bind("<Home>", lambda _e: self._jump_focus(0))
            item.bind("<End>", lambda _e: self._jump_focus(-1))
            item.bind("<FocusIn>", lambda _e, w=item: self._reveal_category(w))
            item.bind("<Enter>", lambda _e, w=item: self._hover(w, True))
            item.bind("<Leave>", lambda _e, w=item: self._hover(w, False))
            self.nav_items[category.id] = item
        fonts = [tkfont.Font(root=self, font=self._f(tokens.font_size_small, weight))
                 for weight in ("normal", "bold")]
        wanted = max((font.measure(item.cget("text") + " •")
                      for item in self.nav_items.values() for font in fonts), default=0)
        self._wanted_nav_width = max(self.nav_width, wanted + 40 + 2 * tokens.focus_width)
        self._resize_navigation(self.nav.master.winfo_width())
        self.navigation.update(list(self.nav_items) or ["general"])
        self._paint_nav()

    def _hover(self, item, inside):
        if item.category_id != self.active:
            item.configure(bg=self._c("hover") if inside else self._c("card_bg"))

    def _paint_nav(self):
        tokens = self.context.tokens
        for cid, item in self.nav_items.items():
            selected = cid == self.active and not self._search_mode
            base = item.cget("text").rstrip(" •")
            dirty = self.draft.is_dirty(cid)
            item.configure(text=base + (" •" if dirty else ""),
                           bg=self._c("selection") if selected else self._c("card_bg"),
                           fg=self._c("selection_text", "#FFFFFF") if selected else self._c("text_secondary"),
                           highlightbackground=self._c("selection") if selected else self._c("card_bg"),
                           font=self._f(tokens.font_size_small, "bold" if selected else "normal"))

    def _step_focus(self, delta):
        cid = self.navigation.step(delta)
        self.select(cid)
        self.nav_items[cid].focus_set()
        return "break"

    def _jump_focus(self, index):
        ids = list(self.nav_items)
        if ids:
            self.select(ids[index])
            self.nav_items[ids[index]].focus_set()
        return "break"

    # -- navigation ------------------------------------------------------
    def select(self, category_id=None):
        """Show one category; unknown/None keeps the active one. Only the content area is rebuilt."""
        self._search_mode = False
        cid = self.navigation.select(category_id)
        self._render_category(cid)
        self._paint_nav()
        self._update_status()
        self.event_generate("<<SettingsCategoryChanged>>", when="tail")
        return cid

    def step(self, delta):
        return self.select(self.navigation.step(delta))

    def _clear_content(self):
        self.controls = {}
        self._errors = {}
        for child in self.content.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0.0)

    def _render_category(self, cid):
        self._clear_content()
        tokens = self.context.tokens
        if not self.nav_items:
            return
        category = self.registry.category(cid)
        right_margin = self._trailing_margin()
        self.category_card = BentoCard(self.content, self.context, key="settings.category", fill_key="card_bg")
        self.category_card.pack(fill="x", padx=(0, right_margin), pady=(0, tokens.gap_default))
        head = self.category_card.body
        fill = self.category_card.fill_color
        tk.Label(head, text=self.registry.label(category, self.language), bg=fill, fg=self._c("text_primary"),
                 font=self._f(tokens.font_size_title, "bold"), anchor="w").pack(fill="x")
        description = self.registry.description(category, self.language)
        if description:
            detail = tk.Label(head, text=description, bg=fill, fg=self._c("text_muted"),
                              font=self._f(tokens.font_size_small), anchor="w", justify="left")
            detail.pack(fill="x", pady=(tokens.gap_compact, 0))
            self._wrap(detail)
        if cid in self.pages:
            page = self.pages[cid](self.content, self.context, self.language)
            if page is not None:
                page.pack(fill="both", expand=True, padx=(0, right_margin))
        cards = self.registry.cards(cid, self.draft.values())
        self._set_enabled(self.defaults_button, bool(cards))
        if not cards and cid not in self.pages:
            tk.Label(head, text=self._t("empty"), bg=fill, fg=self._c("text_muted"), anchor="w",
                     font=self._f(tokens.font_size_body)).pack(fill="x", pady=(tokens.gap_compact, 0))
            return
        if cards:
            max_columns = max(1, min(3, len(cards)))
            self.grid = BentoGrid(
                self.content,
                self.context,
                BentoGridSpec(card_min_width=320, max_columns=max_columns),
            )
            self.grid.pack(fill="x", padx=(0, right_margin))
            for index, (card, settings) in enumerate(cards):
                self.grid.add_card(self._build_card(card, settings, index), None)

    def _build_card(self, card, settings, index):
        tokens = self.context.tokens
        title = self.registry.label(card, self.language)
        subtitle = self.registry.description(card, self.language) or None
        spec = BentoCardSpec(key=f"settings.{card.category}.{card.id}", title=title, subtitle=subtitle, order=index,
                             span="auto")
        widget = BentoCard(self.grid, self.context, spec, fill_key="card_bg")
        body = widget.body
        # Keep the canonical outer card inset; give the final form row breathing room.
        body.pack_configure(pady=(tokens.header_gap if widget.header else 0, tokens.gap_compact))
        fill = widget.fill_color
        for position, setting in enumerate(settings):
            row = tk.Frame(body, bg=fill)
            row.pack(fill="x", pady=(0 if position == 0 else tokens.gap_compact, 0))
            self._build_row(row, setting, fill)
        for label, callback in self.card_actions.get((card.category, card.id), ()):
            button = self.context.make_button(body, label, callback, "button_bg")
            button.pack(anchor="w", fill="x", pady=(tokens.gap_compact, 0))
        return widget

    def _build_row(self, row, setting, fill):
        tokens = self.context.tokens
        label = self.registry.label(setting, self.language)
        locked = bool(setting.requires) and self.is_entitled is not None and not self.is_entitled(setting.requires)
        if setting.kind != "bool":
            title = tk.Label(row, text=label, bg=fill, fg=self._c("text_primary"),
                             font=self._f(tokens.font_size_small, "bold"), anchor="w")
            title.pack(fill="x")
            self._wrap(title)
        if setting.key in self.renderers:
            control = self.renderers[setting.key](row, setting, self.draft, self)
        else:
            control = self._builtin_control(row, setting, label, fill)
        if control is not None:
            if control.winfo_manager() == "":
                control.pack(fill="x", anchor="w")
            control.setting_key = setting.key
            control.accessible_label = setting.accessible_label or label
            self.controls[setting.key] = control
            if locked:
                self._disable(control)
        description = self.registry.description(setting, self.language)
        if description:
            detail = tk.Label(row, text=description, bg=fill, fg=self._c("text_muted"),
                              font=self._f(tokens.font_size_caption), anchor="w", justify="left")
            detail.pack(fill="x")
            self._wrap(detail)
        if setting.requires:
            tk.Label(row, text=self._t("premium"), bg=fill, fg=self._c("warning"),
                     font=self._f(tokens.font_size_caption, "bold"), anchor="w").pack(fill="x")
        error = tk.Label(row, text=self._error_text(setting.key), bg=fill, fg=self._c("danger"),
                         font=self._f(tokens.font_size_caption), anchor="w", justify="left")
        self._wrap(error)
        if error.cget("text"):
            error.pack(fill="x")
        self._errors[setting.key] = error

    @staticmethod
    def _set_enabled(widget, flag):
        """Restore defaults only where the category has settings (pages such as about have none)."""
        if hasattr(widget, "set_enabled"):
            widget.set_enabled(flag)
            return
        try:
            widget.configure(state="normal" if flag else "disabled")
        except tk.TclError:
            pass

    def _disable(self, widget):
        try:
            widget.configure(state="disabled")
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            self._disable(child)

    def _builtin_control(self, row, setting, label, fill):
        tokens = self.context.tokens
        value = self.draft.value(setting.key)
        common = dict(bg=fill, fg=self._c("text_primary"), font=self._f(tokens.font_size_small),
                      activebackground=fill, activeforeground=self._c("text_primary"), highlightthickness=1,
                      highlightbackground=fill, highlightcolor=self._c("focus"), takefocus=True)
        if setting.kind == "bool":
            var = tk.BooleanVar(master=row, value=bool(value))
            widget = GlideCheckbutton(row, text=label, variable=var, anchor="w", selectcolor=self._c("input", fill),
                                    command=lambda: self._write(setting.key, var.get()), **common)
            widget.variable = var
            self._wrap(widget)
            return widget
        if setting.kind == "choice":
            names = (setting.choice_labels or {})
            names = names.get(self.language.split("-")[0]) or names.get("en") or {}
            var = tk.StringVar(master=row, value=value)
            if len(setting.choices) <= 4:
                frame = _RadioFlowFrame(row, bg=fill, gap_x=tokens.gap_compact, gap_y=max(2, tokens.gap_compact // 2))
                for choice in setting.choices:
                    rb = GlideRadiobutton(frame, text=names.get(choice, str(choice)), value=choice, variable=var,
                                          selectcolor=self._c("input", fill),
                                          command=lambda: self._write(setting.key, var.get()), **common)
                    frame.add_option(rb)
                frame.arrange_now()
            else:
                frame = tk.Frame(row, bg=fill)
                shown = tk.StringVar(master=row)
                colors = dict(bg=self._c("input", fill), fg=self._c("text_primary"),
                              font=self._f(tokens.font_size_small))
                menu = tk.Menubutton(frame, textvariable=shown, relief="flat", indicatoron=True, anchor="w",
                                     highlightthickness=1, highlightbackground=self._c("line"),
                                     highlightcolor=self._c("focus"), takefocus=True, **colors)
                entries = menu["menu"] = tk.Menu(menu, tearoff=False, **colors)
                entries = menu.nametowidget(entries)
                for choice in setting.choices:
                    entries.add_radiobutton(label=names.get(choice, str(choice)), value=choice, variable=var,
                                            command=lambda: self._write(setting.key, var.get()))

                def show(*_args):
                    shown.set(names.get(var.get(), var.get()))
                trace = var.trace_add("write", show)
                menu.bind("<Destroy>", lambda e, v=var, t=trace: self._untrace(e, menu, v, t), add="+")
                show()
                menu.shown = shown
                menu.pack(side="left")
            frame.variable = var
            return frame
        raw = self.draft.raw(setting.key)
        display = raw if raw is not None else ("" if value is None else str(value))
        var = tk.StringVar(master=row, value=display)
        entry_opts = dict(textvariable=var, relief="flat", bg=self._c("input", fill), fg=self._c("text_primary"),
                          insertbackground=self._c("text_primary"), highlightthickness=1,
                          highlightbackground=self._c("input_border"), highlightcolor=self._c("focus"),
                          font=self._f(tokens.font_size_body))
        if setting.kind in ("int", "float"):
            low = setting.minimum if setting.minimum is not None else -1e9
            high = setting.maximum if setting.maximum is not None else 1e9
            step = 1 if setting.kind == "int" else 0.05
            widget = padded_entry(row, widget_type=tk.Spinbox, from_=low, to=high, increment=step, width=10, **entry_opts)
            var.set(display)
        else:
            widget = padded_entry(row, width=32, **entry_opts)
        widget.field_frame.pack(fill="x")
        widget.variable = var
        trace = var.trace_add("write", lambda *_a: self._write_text(setting, var.get()))
        widget.bind("<Destroy>", lambda e, v=var, t=trace: self._untrace(e, widget, v, t), add="+")
        return widget

    @staticmethod
    def _untrace(event, widget, var, trace):
        if event.widget is widget:
            try:
                var.trace_remove("write", trace)
            except tk.TclError:
                pass

    def _write_text(self, setting, raw):
        if setting.kind in ("int", "float"):
            try:
                number = float(raw.replace(",", "."))
                value = int(number) if setting.kind == "int" and number == int(number) else number
            except (ValueError, OverflowError):
                self.draft.mark_invalid(setting.key, self._t("invalid_number"), raw=raw)
                return
            self.draft.set(setting.key, value, raw=raw)
        else:
            self.draft.set(setting.key, raw, raw=raw)

    def _write(self, key, value):
        self.draft.set(key, value)

    def _error_text(self, key):
        """Validation message without the technical key prefix."""
        text = self.draft.errors.get(key, "")
        return text[len(key) + 2:] if text.startswith(key + ": ") else text

    def _draft_changed(self, key):
        label = self._errors.get(key)
        if label is not None and label.winfo_exists():
            text = self._error_text(key)
            label.configure(text=text)
            if text and not label.winfo_manager():
                label.pack(fill="x")
            elif not text and label.winfo_manager():
                label.pack_forget()
        self._paint_nav()
        self._update_status()

    def _update_status(self, text=None):
        if text is not None:
            self._status_text = text
        elif self.draft.is_dirty():
            self._status_text = f"{self._t('unsaved')} ({len(set(self.draft.dirty_keys) | set(self.draft.errors))})"
        elif self._status_text not in (self._t("saved"), self._t("save_failed")):
            self._status_text = ""
        self.status_label.configure(text=self._status_text,
                                    fg=self._c("warning") if self.draft.is_dirty() else self._c("text_muted"))
        if self._status_text and not self.status_label.winfo_manager():
            self.status_label.pack(side="top", fill="x", before=self.action_buttons,
                                   pady=(0, self.context.tokens.gap_compact))
        elif not self._status_text:
            self.status_label.pack_forget()

    # -- actions ---------------------------------------------------------
    def save(self):
        """Commit the draft through the host's `on_save`. Returns `(ok, problems)`."""
        focus = self.on_validate() if self.on_validate is not None else next(iter(self.draft.errors), None)
        if focus is not None:
            problem = self.draft.errors.get(focus) or self._t("save_failed")
            self._update_status(problem)
            self.focus_setting(focus)
            return False, [problem]
        if not self.draft.is_dirty():
            self._update_status(self._t("no_changes"))
            if self.on_saved is not None:
                self.on_saved(False)
            return True, []
        ok, problems = self.draft.commit(self.on_save or (lambda _values: None))
        self._update_status(self._t("saved") if ok else f"{self._t('save_failed')}: {problems[0]}")
        if ok:
            if self.on_saved is not None:
                self.on_saved(True)
            else:
                self._build_nav()
                self._render_category(self.active)
        return ok, problems

    def discard(self):
        self.draft.revert()
        self._status_text = ""
        self._render_category(self.active)
        self._update_status()

    def restore_defaults(self):
        """Defaults of the active category into the draft (saved only with Save)."""
        changed = self.draft.restore_defaults(self.active)
        self._render_category(self.active)
        self._update_status()
        return changed

    # -- search ----------------------------------------------------------
    def focus_search(self):
        self.search_entry.focus_set()
        return "break"

    def search(self, text):
        """Show matching settings across categories; empty text returns to the active category."""
        if self.search_var.get() != text:
            self.search_var.set(text)
            return self._last_hits
        if not text.strip():
            self._last_hits = []
            if self._search_mode:
                self.select(self.active)
            return []
        self._search_mode = True
        hits = self.registry.search(text, self.language, self.draft.values())
        self._last_hits = hits
        self._clear_content()
        tokens = self.context.tokens
        self.results_card = BentoCard(self.content, self.context, key="settings.results", fill_key="card_bg")
        self.results_card.pack(fill="x", padx=(0, self._trailing_margin()), pady=(0, tokens.gap_default))
        results_body = self.results_card.body
        fill = self.results_card.fill_color
        tk.Label(results_body, text=self._t("results") if hits else self._t("no_results"), bg=fill,
                 fg=self._c("text_primary"), font=self._f(tokens.font_size_title, "bold"),
                 anchor="w").pack(fill="x", pady=(0, tokens.gap_compact if hits else 0))
        self.result_items = []
        for hit in hits:
            category = self.registry.label(self.registry.category(hit.category), self.language)
            item = tk.Label(results_body, text=f"{hit.label}  ·  {category}", anchor="w", padx=12, pady=6,
                            cursor="hand2", takefocus=True, bg=self._c("card_bg"), fg=self._c("text_primary"),
                            font=self._f(tokens.font_size_small), highlightthickness=tokens.focus_width,
                            highlightbackground=self._c("card_bg"), highlightcolor=self._c("focus"))
            item.pack(fill="x", pady=1)
            self._wrap(item, reserve=30)
            for seq in ("<Button-1>", "<Return>", "<space>"):
                item.bind(seq, lambda _e, h=hit: (self._open_hit(h), "break")[1])
            item.bind("<Escape>", self._clear_search)
            self.result_items.append(item)
        self._paint_nav()
        return hits

    _last_hits = ()

    def _search_enter(self, _event=None):
        if self._search_mode and getattr(self, "result_items", None):
            self.result_items[0].focus_set()
        return "break"

    def _open_hit(self, hit):
        self.search_var.set("")
        self.select(hit.category)
        self.focus_setting(hit.key)

    def _clear_search(self, _event=None):
        if not self.search_var.get() and not self._search_mode and self.modal:
            return None
        self.search_var.set("")
        item = self.nav_items.get(self.active)
        if item is not None:
            item.focus_set()
        return "break"

    def focus_setting(self, key):
        """Focus the control of `key` (selects its category first) and scroll it into view."""
        category = self.registry.category_of(key)
        if self._search_mode:
            self.search_var.set("")
        if category != self.active:
            self.select(category)
        control = self.controls.get(key)
        if control is None:
            return None
        target = control
        pending = [control]
        while pending:
            candidate = pending.pop(0)
            if str(candidate.cget("takefocus")) not in ("0", ""):
                target = candidate
                break
            pending[0:0] = candidate.winfo_children()
        resolver = getattr(control, "settings_focus_target", None)
        if resolver is not None:
            target = resolver() or target
        self.update_idletasks()
        try:
            top = target.winfo_rooty() - self.content.winfo_rooty()
            height = max(1, self.content.winfo_height())
            self.canvas.yview_moveto(max(0.0, (top - 40) / height))
        except tk.TclError:
            pass
        target.focus_set()
        return target

    # -- theme and language ----------------------------------------------
    def set_language(self, language):
        self.language = language
        self.texts = {**default_texts(language), **self._texts_override}
        self._rebuild()

    def refresh(self):
        """Rebuild after the host's entitlements changed (Bento 0.8.0); the draft is kept."""
        self._rebuild()

    def update_theme(self, context):
        self.context = context
        self._rebuild()

    def _clear_search_trace(self):
        trace = getattr(self, "_search_trace", None)
        var = getattr(self, "search_var", None)
        self._search_trace = None
        if trace is not None and var is not None:
            try:
                var.trace_remove("write", trace)
            except tk.TclError:
                pass

    def _rebuild(self):
        active = self.active
        query = self.search_var.get()
        self._clear_search_trace()
        for child in self.winfo_children():
            child.destroy()
        self.configure(bg=self._c("canvas_bg"))
        self._build()
        self.navigation.select(active)
        self.select(active)
        if query:
            self.search_var.set(query)

    def _on_destroy(self, event):
        if event.widget is self:
            self._clear_search_trace()
            if self._stop_draft is not None:
                self._stop_draft()
                self._stop_draft = None
