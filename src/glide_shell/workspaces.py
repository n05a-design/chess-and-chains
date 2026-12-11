# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 24: workspaces – navigation, views, sidebar and status for any host (Shell 0.15.0).

A host registers its product areas (Glide: lists and pages; STEPS: keyboard,
theory, library; Chess & Chains: board, games, training) as *workspaces*; the
shell provides the navigation sidebar, the view area, lazy view creation,
keyboard switching, a status line and orderly teardown. The shell knows no
product data model: a workspace is an id, a title and a factory.

Public interface:

- `Workspace(id, title, factory, group="", order=0, shortcut=None,
  keep_alive=True, actions=())` – `factory(master, host)` returns the view
  widget; `actions` are `(label, callback)` pairs offered in the toolbar of
  the view area. A view may define `on_show()`, `on_hide()` and `on_close()`.
- `WorkspaceRegistry(workspaces=())` (Tk-free): `register`, `get`, `ordered()`
  (by group, order, registration), `groups()`, `ids()`, `neighbour(id, step)`.
- `WorkspaceHost(master, registry, roles, on_change=None, font=None)` – frame
  with sidebar, view area and status line. `show(id)` creates the view on
  first use and keeps it (`keep_alive`) or rebuilds it; `current`, `view(id)`,
  `next(step=1)`, `set_status(text)`, `set_theme(roles)`, `bind_shortcuts(
  widget, platform)` (Ctrl/Cmd+number per `shortcut`, Ctrl+Tab cycling),
  `close()` calls `on_close` of every live view, then destroys them; also
  run automatically when the host frame is destroyed.

Sidebar contract (Shell 0.15.0, D113; binding for every Glide host):

- One toggle cycles `expanded` -> `compact` -> `hidden` -> `expanded`
  (`SIDEBAR_STATES`, `next_sidebar_state`). The toggle lives outside the
  sidebar (action bar, or a host header via `make_sidebar_toggle(master)`),
  so it stays reachable when the sidebar is hidden. Its tooltip names the
  next step (`sidebar_toggle_action`: `collapse`, `hide`, `show`).
- The user's choice and the shown state are separate: `effective_sidebar_state(
  user, width, compact_below, hide_below)` narrows only for the window size and
  never rewrites the stored choice. `migrate_sidebar_state(visible, narrow)`
  maps the former two booleans `sidebar_visible`/`sidebar_narrow`.
- Anatomy: navigation on top, a middle part that scrolls when needed, and a
  footer with the settings button anchored at the bottom (`on_settings`). In
  `compact` the footer shows only the gear, with tooltip; in `hidden` settings
  stay reachable through the host's menu and Cmd/Ctrl+,.
- `WorkspaceHost(..., sidebar_state="expanded", on_sidebar_state=None,
  on_settings=None, labels=None, compact_below=0, hide_below=0,
  sidebar_width=200, compact_width=56, toggle_in_actionbar=True)`;
  `Workspace.sidebar=False` hides the sidebar for a workspace that brings its own
  side panel (the toggle and the stored choice stay unchanged; `sidebar_applies()`);
  `sidebar_state` (effective), `sidebar_user_state`, `set_sidebar_state(state)`,
  `toggle_sidebar()`, `set_available_width(width)`, `make_sidebar_toggle(master)`.
  `labels` supplies visible texts (`collapse`, `hide`, `show`, `settings`).
  `Workspace.icon` is the glyph shown in `compact`.

Scrolling (Shell 0.15.0): `ScrollRouter.for_widget(widget).register(area)`
binds wheel, Button-4/5 and Tk 9 `<TouchpadScroll>` once on the toplevel tag
(every descendant carries it, also ones created later; no `bind_all`). The
nearest registered area scrolls; Text/Listbox/Treeview children and widgets
with their own wheel binding keep the event, so one turn never moves two
containers. Lifecycle: the toplevel; `close()` removes the bindings, areas
unregister on `<Destroy>`. Tk-free rules: `wheel_units`, `touchpad_vertical`,
`WheelAccumulator`.

Errors: unknown ids raise `KeyError`; an exception in a view factory is
reported through `on_error(workspace, exc)` (default: re-raise) and leaves the
previous view visible.
"""
from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass, field
from typing import Callable

from glide_shell import app_host, color_roles, custom_controls
from glide_shell.controls import ShellButton, Tooltip, _font

SIDEBAR_STATES = ("expanded", "compact", "hidden")
SIDEBAR_LABELS = {"collapse": "Collapse sidebar", "hide": "Hide sidebar", "show": "Show sidebar",
                  "settings": "Settings"}
SETTINGS_GLYPH = "\u2699"
TOGGLE_GLYPH = "\u25E7"


def next_sidebar_state(state):
    """Next state of the single toggle; unknown values restart at `expanded`."""
    if state not in SIDEBAR_STATES:
        return SIDEBAR_STATES[0]
    return SIDEBAR_STATES[(SIDEBAR_STATES.index(state) + 1) % len(SIDEBAR_STATES)]


def sidebar_toggle_action(state):
    """Label key for the toggle in `state`: what the next click does."""
    return {"expanded": "collapse", "compact": "hide"}.get(state, "show")


def effective_sidebar_state(user_state, width=None, compact_below=0, hide_below=0):
    """Shown state: the user's choice, narrowed (never widened) by the window width."""
    state = user_state if user_state in SIDEBAR_STATES else SIDEBAR_STATES[0]
    if width is None or width <= 1:
        return state
    if hide_below and width < hide_below:
        return "hidden"
    if compact_below and width < compact_below and state == "expanded":
        return "compact"
    return state


def migrate_sidebar_state(visible=True, narrow=False, stored=None):
    """Stored state wins; otherwise map the former `sidebar_visible`/`sidebar_narrow`."""
    if stored in SIDEBAR_STATES:
        return stored
    if not visible:
        return "hidden"
    return "compact" if narrow else "expanded"


# --- Scrolling ------------------------------------------------------------------
WHEEL_SEQUENCES = ("<MouseWheel>", "<Button-4>", "<Button-5>", "<TouchpadScroll>")
NATIVE_SCROLL_CLASSES = frozenset({"Text", "Listbox", "Treeview"})
TOUCHPAD_PIXELS_PER_UNIT = 20
_SHIFT = 0x0001


def wheel_units(num, delta, windowing, tk_major):
    """Signed units (positive = down) of one wheel event.

    X11 Tk 8.6: Button-4/5 per notch. Windows and every Tk 9 platform: 120 per
    notch (fractions for precise wheels). Aqua Tk 8.6: whole lines.
    """
    if num == 4:
        return -1.0
    if num == 5:
        return 1.0
    if not delta:
        return 0.0
    if windowing == "aqua" and tk_major < 9 and abs(delta) < 120:
        return float(-delta)
    return -delta / 120.0


def touchpad_vertical(delta):
    """Vertical pixels of a Tk 9 `<TouchpadScroll>` delta (signed low 16 bits)."""
    vertical = int(delta) & 0xFFFF
    return vertical - 0x10000 if vertical >= 0x8000 else vertical


class WheelAccumulator:
    """Keeps fractional units so slow trackpad motion still scrolls."""

    def __init__(self):
        self.rest = 0.0

    def take(self, units):
        if units and self.rest and (units > 0) != (self.rest > 0):
            self.rest = 0.0
        self.rest += units
        whole = int(self.rest)
        self.rest -= whole
        return whole


def _number(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


class ScrollRouter:
    """Routes wheel events of one toplevel to the nearest registered area."""

    def __init__(self, toplevel):
        self.toplevel = toplevel
        self._areas = {}
        self._rests = {}
        self.windowing = str(toplevel.tk.call("tk", "windowingsystem"))
        try:
            self.tk_major = int(str(toplevel.tk.call("info", "patchlevel")).split(".")[0])
        except (tk.TclError, ValueError):
            self.tk_major = 8
        self._bindings = []
        for sequence in WHEEL_SEQUENCES:
            handler = self._on_touchpad if sequence == "<TouchpadScroll>" else self._on_wheel
            try:
                self._bindings.append((sequence, toplevel.bind(sequence, handler, add="+")))
            except tk.TclError:  # <TouchpadScroll> exists from Tk 9 on
                continue
        self._destroy_id = toplevel.bind("<Destroy>", self._on_destroy, add="+")
        self.closed = False

    @classmethod
    def for_widget(cls, widget):
        toplevel = widget.winfo_toplevel()
        router = getattr(toplevel, "_shell_scroll_router", None)
        if router is None or router.closed:
            router = cls(toplevel)
            toplevel._shell_scroll_router = router
        return router

    def register(self, area, scroll=None, target=None):
        """Wheel turns over `area` and every later descendant scroll it.

        `scroll(steps)` replaces the default `yview_scroll` of `target` (or `area`).
        """
        key = str(area)
        self._areas[key] = scroll or _yview_scroller(target if target is not None else area)
        self._rests[key] = WheelAccumulator()
        area.bind("<Destroy>", lambda event, k=key: self._forget(event, k), add="+")

    def unregister(self, area):
        self._areas.pop(str(area), None)
        self._rests.pop(str(area), None)

    def areas(self):
        return list(self._areas)

    def _forget(self, event, key):
        if str(event.widget) == key:
            self._areas.pop(key, None)
            self._rests.pop(key, None)

    def close(self):
        if self.closed:
            return
        self.closed = True
        for sequence, funcid in self._bindings:
            try:
                self.toplevel.unbind(sequence, funcid)
            except tk.TclError:
                pass
        try:
            self.toplevel.unbind("<Destroy>", self._destroy_id)
        except tk.TclError:
            pass
        self._bindings, self._areas, self._rests = [], {}, {}
        if getattr(self.toplevel, "_shell_scroll_router", None) is self:
            self.toplevel._shell_scroll_router = None

    def _on_destroy(self, event):
        if event.widget is self.toplevel:
            self.close()

    def _on_touchpad(self, event):
        return self.route(event.widget, -touchpad_vertical(_number(getattr(event, "delta", 0))) / TOUCHPAD_PIXELS_PER_UNIT)

    def _on_wheel(self, event):
        if _number(getattr(event, "state", 0)) & _SHIFT:
            return None
        num = getattr(event, "num", None)
        num = num if num in (4, 5) else None
        delta = 0 if num else _number(getattr(event, "delta", 0))
        return self.route(event.widget, wheel_units(num, delta, self.windowing, self.tk_major))

    def route(self, widget, units):
        """Scroll the nearest area above `widget`; returns "break" when handled."""
        if isinstance(widget, str):
            try:
                widget = self.toplevel.nametowidget(widget)
            except (KeyError, tk.TclError):
                return None
        if not units:
            return None
        direction = 1 if units > 0 else -1
        current, first = widget, True
        while current is not None:
            key = str(current)
            scroll = self._areas.get(key)
            if scroll is not None:
                steps = self._rests[key].take(units)
                if steps:
                    scroll(steps)
                return "break"
            if first and _own_wheel_binding(current):
                return None
            if current.winfo_class() in NATIVE_SCROLL_CLASSES and _can_scroll(current, direction):
                return "break"
            if current is self.toplevel:
                break
            current, first = current.master, False
        return None


def _yview_scroller(widget):
    def scroll(steps):
        widget.yview_scroll(steps, "units")
    return scroll


def _can_scroll(widget, direction):
    try:
        first, last = widget.yview()
    except (tk.TclError, AttributeError, ValueError):
        return False
    return first > 0.0 if direction < 0 else last < 1.0


def _own_wheel_binding(widget):
    try:
        return any(widget.bind(sequence) for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"))
    except tk.TclError:
        return False


@dataclass(frozen=True)
class Workspace:
    id: str
    title: str
    factory: Callable
    group: str = ""
    order: int = 0
    shortcut: str | None = None
    keep_alive: bool = True
    actions: tuple = field(default=())
    icon: str = ""
    sidebar: bool = True

    def __post_init__(self):
        if not str(self.id).strip() or not str(self.title).strip():
            raise ValueError("Workspace needs id and title")
        if not callable(self.factory):
            raise ValueError(f"Workspace {self.id!r}: factory must be callable")
        object.__setattr__(self, "actions", tuple(self.actions))


class WorkspaceRegistry:
    def __init__(self, workspaces=()):
        self._items = {}
        for workspace in workspaces:
            self.register(workspace)

    def register(self, workspace):
        if not isinstance(workspace, Workspace):
            raise TypeError("only Workspace objects can be registered")
        if workspace.id in self._items:
            raise ValueError(f"duplicate workspace id {workspace.id!r}")
        if workspace.shortcut and any(w.shortcut == workspace.shortcut for w in self._items.values()):
            raise ValueError(f"shortcut {workspace.shortcut!r} already used")
        self._items[workspace.id] = workspace
        return workspace

    def get(self, workspace_id):
        return self._items[workspace_id]

    def ordered(self):
        position = {key: index for index, key in enumerate(self._items)}
        gruppen = list(dict.fromkeys(w.group for w in self._items.values()))
        return sorted(self._items.values(), key=lambda w: (gruppen.index(w.group), w.order, position[w.id]))

    def ids(self):
        return [w.id for w in self.ordered()]

    def groups(self):
        ergebnis = {}
        for workspace in self.ordered():
            ergebnis.setdefault(workspace.group, []).append(workspace)
        return ergebnis

    def neighbour(self, workspace_id, step=1):
        ids = self.ids()
        return ids[(ids.index(workspace_id) + step) % len(ids)]

    def __len__(self):
        return len(self._items)


class WorkspaceHost(tk.Frame):
    """Sidebar navigation, view area and status line for registered workspaces."""

    def __init__(self, master, registry, roles, on_change=None, on_error=None, font=None, *,
                 sidebar_state="expanded", on_sidebar_state=None, on_settings=None, labels=None,
                 compact_below=0, hide_below=0, sidebar_width=200, compact_width=56,
                 toggle_in_actionbar=True):
        self.roles = color_roles.complete(roles)
        super().__init__(master, bg=self.roles["bg"])
        self.registry, self.on_change, self.on_error = registry, on_change, on_error
        self.font = _font(self, font, 10)
        self.current = None
        self._views = {}
        self._closed = False
        self.labels = dict(SIDEBAR_LABELS, **(labels or {}))
        self.on_settings, self.on_sidebar_state = on_settings, on_sidebar_state
        self.compact_below, self.hide_below = int(compact_below), int(hide_below)
        self.sidebar_width, self.compact_width = int(sidebar_width), int(compact_width)
        self.sidebar_user_state = migrate_sidebar_state(stored=sidebar_state)
        self._available_width = None
        self.sidebar_state = self.sidebar_user_state
        self._toggles = []
        self._tooltips = []

        self.sidebar = tk.Frame(self, bg=self.roles["card"], width=self.sidebar_width)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        # Footer first, so it keeps its place at the bottom while the middle scrolls.
        self.sidebar_footer = tk.Frame(self.sidebar, bg=self.roles["card"])
        self.sidebar_footer.pack(side="bottom", fill="x")
        self.sidebar_divider = tk.Frame(self.sidebar, bg=self.roles["line"], height=1)
        self.sidebar_body = tk.Frame(self.sidebar, bg=self.roles["card"])
        self.sidebar_body.pack(side="top", fill="both", expand=True)
        self.sidebar_canvas = tk.Canvas(self.sidebar_body, bg=self.roles["card"], highlightthickness=0, bd=0,
                                        takefocus=0, yscrollincrement=12)
        self.sidebar_scrollbar = custom_controls.ThemedAutoScrollbar(
            self.sidebar_body, self.roles["card"], self.roles["line"], self.roles["muted"], self.roles["text"],
            width=10)
        self.sidebar_scrollbar.set_command(self.sidebar_canvas.yview)
        self.sidebar_canvas.configure(yscrollcommand=self._sidebar_scrolled)
        self.sidebar_canvas.pack(side="left", fill="both", expand=True)
        self.sidebar_nav = tk.Frame(self.sidebar_canvas, bg=self.roles["card"])
        self._nav_window = self.sidebar_canvas.create_window(0, 0, window=self.sidebar_nav, anchor="nw")
        self.sidebar_canvas.bind("<Configure>", self._fit_nav, add="+")
        self.sidebar_nav.bind("<Configure>", self._nav_resized, add="+")
        self.settings_button = None

        rechts = tk.Frame(self, bg=self.roles["bg"])
        rechts.pack(side="left", fill="both", expand=True)
        self.actionbar = tk.Frame(rechts, bg=self.roles["bg"])
        self.actionbar.pack(side="top", fill="x")
        self.area = tk.Frame(rechts, bg=self.roles["bg"])
        self.area.pack(side="top", fill="both", expand=True)
        self.status = tk.Label(rechts, text="", anchor="w", bg=self.roles["card"], fg=self.roles["muted"],
                               font=self.font, padx=8, pady=3)
        self.status.pack(side="bottom", fill="x")
        self.nav_buttons = {}
        self.sidebar_toggle = self.make_sidebar_toggle(self.actionbar) if toggle_in_actionbar else None
        if self.sidebar_toggle is not None:
            self.sidebar_toggle.pack(side="left", padx=(8, 0), pady=4)
        ScrollRouter.for_widget(self).register(self.sidebar_canvas)
        self._build_nav()
        self._apply_sidebar()
        self.bind("<Configure>", self._on_resize, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    # --- Seitenleiste ----------------------------------------------------------
    def make_sidebar_toggle(self, master):
        """The single toggle, placed where it stays visible (action bar or host header)."""
        knopf = ShellButton(master, TOGGLE_GLYPH, self.toggle_sidebar, self.roles, variant="quiet",
                            icon=True, font=self.font)
        self._toggles.append(knopf)
        self._tooltips.append(Tooltip(knopf, lambda: self.labels[sidebar_toggle_action(self.sidebar_state)],
                                      self.roles))
        return knopf

    def toggle_sidebar(self):
        """One click = next state, counted from what the user currently sees."""
        return self.set_sidebar_state(next_sidebar_state(self.sidebar_state))

    def set_sidebar_state(self, state, persist=True):
        if state not in SIDEBAR_STATES:
            raise ValueError(f"unknown sidebar state {state!r}")
        if not self.sidebar_applies():
            # Panel workspace: the choice stays as it is and nothing is persisted.
            return self.sidebar_state
        self.sidebar_user_state = state
        self._apply_sidebar()
        if persist and callable(self.on_sidebar_state):
            self.on_sidebar_state(state)
        return self.sidebar_state

    def set_available_width(self, width):
        """Responsive narrowing; the stored user choice stays untouched."""
        self._available_width = width
        self._apply_sidebar()
        return self.sidebar_state

    def _on_resize(self, event):
        if event.widget is self and (self.compact_below or self.hide_below):
            neu = effective_sidebar_state(self.sidebar_user_state, event.width, self.compact_below, self.hide_below)
            if neu != self.sidebar_state:
                self.set_available_width(event.width)
            else:
                self._available_width = event.width

    def sidebar_applies(self):
        """False while the current workspace brings its own side panel (`Workspace.sidebar`)."""
        try:
            return self.current is None or bool(self.registry.get(self.current).sidebar)
        except KeyError:
            return True

    def _apply_sidebar(self):
        state = effective_sidebar_state(self.sidebar_user_state, self._available_width,
                                        self.compact_below, self.hide_below)
        self.sidebar_state = state
        if state == "hidden" or not self.sidebar_applies():
            fokus = self.focus_get() if self.winfo_exists() else None
            self.sidebar.pack_forget()
            if fokus is not None and (str(fokus) == str(self.sidebar) or str(fokus).startswith(str(self.sidebar) + ".")):
                ziel = self._toggles[0] if self._toggles and self.sidebar_applies() else self.area
                ziel.focus_set()
        else:
            self.sidebar.configure(width=self.sidebar_width if state == "expanded" else self.compact_width)
            if not self.sidebar.winfo_manager():
                self.sidebar.pack(side="left", fill="y", before=self.area.master)
            if getattr(self, "_built_state", None) != state:
                self._build_nav()
                self._build_footer()
                self._built_state = state
        wirksam = self.sidebar_applies()
        for knopf in self._toggles:
            knopf.set_enabled(wirksam)
            knopf._draw()

    def _sidebar_scrolled(self, first, last):
        self.sidebar_scrollbar.set(first, last)
        noetig = float(first) > 0.0 or float(last) < 1.0
        if noetig and not self.sidebar_scrollbar.winfo_manager():
            self.sidebar_scrollbar.pack(side="right", fill="y", before=self.sidebar_canvas)
        elif not noetig and self.sidebar_scrollbar.winfo_manager():
            self.sidebar_scrollbar.pack_forget()

    def _fit_nav(self, event):
        self.sidebar_canvas.itemconfigure(self._nav_window, width=event.width)

    def _nav_resized(self, _event=None):
        self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox(self._nav_window))

    def _reveal_nav(self, widget):
        try:
            top = widget.winfo_y()
            bottom = top + widget.winfo_height()
            sicht = self.sidebar_canvas.canvasy(0)
            hoehe = self.sidebar_canvas.winfo_height()
            gesamt = max(1, self.sidebar_nav.winfo_height())
            if top < sicht:
                self.sidebar_canvas.yview_moveto(top / gesamt)
            elif bottom > sicht + hoehe:
                self.sidebar_canvas.yview_moveto((bottom - hoehe) / gesamt)
        except tk.TclError:
            pass

    def _build_footer(self):
        for kind in self.sidebar_footer.winfo_children():
            kind.destroy()
        self._prune_tooltips()
        self.settings_button = None
        if not callable(self.on_settings):
            self.sidebar_divider.pack_forget()
            return
        self.sidebar_divider.pack(side="bottom", fill="x", before=self.sidebar_footer)
        if self.sidebar_state == "compact":
            knopf = ShellButton(self.sidebar_footer, SETTINGS_GLYPH, self.on_settings, self.roles, variant="quiet",
                                icon=True, font=self.font)
            knopf.pack(pady=8)
            self._tooltips.append(Tooltip(knopf, lambda: self.labels["settings"], self.roles))
        else:
            knopf = ShellButton(self.sidebar_footer, f"{SETTINGS_GLYPH}  {self.labels['settings']}",
                                self.on_settings, self.roles, variant="quiet",
                                width=self.sidebar_width - 16, font=self.font)
            knopf.pack(padx=8, pady=8, anchor="w")
        self.settings_button = knopf

    # --- Navigation ------------------------------------------------------------
    def _prune_tooltips(self):
        lebend = []
        for tip in self._tooltips:
            try:
                if tip.widget.winfo_exists():
                    lebend.append(tip)
                    continue
            except tk.TclError:
                pass
            tip.hide()
        self._tooltips = lebend

    def _build_nav(self):
        for kind in self.sidebar_nav.winfo_children():
            kind.destroy()
        self._prune_tooltips()
        self.nav_buttons = {}
        kompakt = self.sidebar_state == "compact"
        for gruppe, eintraege in self.registry.groups().items():
            if gruppe and not kompakt:
                tk.Label(self.sidebar_nav, text=gruppe, anchor="w", bg=self.roles["card"], fg=self.roles["muted"],
                         font=self.font, padx=10).pack(fill="x", pady=(10, 2))
            elif gruppe:
                tk.Frame(self.sidebar_nav, bg=self.roles["line"], height=1).pack(fill="x", padx=12, pady=6)
            for workspace in eintraege:
                if kompakt:
                    zeichen = workspace.icon or workspace.title[:1].upper()
                    knopf = ShellButton(self.sidebar_nav, zeichen, lambda w=workspace.id: self.show(w),
                                        self.roles, variant="quiet", icon=True, font=self.font)
                    knopf.pack(pady=1)
                    self._tooltips.append(Tooltip(knopf, workspace.title, self.roles))
                else:
                    knopf = ShellButton(self.sidebar_nav, workspace.title, lambda w=workspace.id: self.show(w),
                                        self.roles, variant="quiet", width=self.sidebar_width - 16, font=self.font)
                    knopf.pack(padx=8, pady=1, anchor="w")
                knopf.bind("<Up>", lambda _e, w=workspace.id: self._focus_nav(w, -1))
                knopf.bind("<Down>", lambda _e, w=workspace.id: self._focus_nav(w, 1))
                knopf.bind("<FocusIn>", lambda _e, k=knopf: self._reveal_nav(k), add="+")
                self.nav_buttons[workspace.id] = knopf
        self._mark_current()

    def _focus_nav(self, workspace_id, step):
        self.nav_buttons[self.registry.neighbour(workspace_id, step)].focus_set()
        return "break"

    def _mark_current(self):
        for workspace_id, knopf in self.nav_buttons.items():
            knopf.variant = "primary" if workspace_id == self.current else "quiet"
            knopf._draw()

    # --- Ansichten -------------------------------------------------------------
    def view(self, workspace_id):
        return self._views.get(workspace_id)

    def live_views(self):
        return dict(self._views)

    def show(self, workspace_id):
        workspace = self.registry.get(workspace_id)
        if workspace_id == self.current:
            return self._views.get(workspace_id)
        ansicht = self._views.get(workspace_id)
        if ansicht is None:
            try:
                ansicht = workspace.factory(self.area, self)
            except Exception as fehler:  # pylint: disable=broad-except
                if self.on_error is None:
                    raise
                self.on_error(workspace, fehler)
                return None
            self._views[workspace_id] = ansicht
        vorher = self.current
        if vorher is not None:
            alt = self._views.get(vorher)
            if alt is not None:
                _call(alt, "on_hide")
                alt.pack_forget()
                if not self.registry.get(vorher).keep_alive:
                    _call(alt, "on_close")
                    alt.destroy()
                    del self._views[vorher]
        ansicht.pack(fill="both", expand=True)
        self.current = workspace_id
        self._apply_sidebar()
        self._build_actions(workspace)
        _call(ansicht, "on_show")
        self._mark_current()
        if callable(self.on_change):
            self.on_change(workspace_id)
        return ansicht

    def next(self, step=1):
        if not len(self.registry):
            return None
        start = self.current or self.registry.ids()[0]
        return self.show(self.registry.neighbour(start, step) if self.current else start)

    def _build_actions(self, workspace):
        for kind in self.actionbar.winfo_children():
            if kind not in self._toggles:
                kind.destroy()
        for label, callback in workspace.actions:
            ShellButton(self.actionbar, label, callback, self.roles, size="small", font=self.font).pack(
                side="left", padx=(8, 0), pady=4)

    # --- Status, Theme, Kürzel -------------------------------------------------
    def set_status(self, text):
        self.status.configure(text=str(text))

    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        t = self.roles
        for widget in (self, self.area, self.actionbar, self.area.master):
            widget.configure(bg=t["bg"])
        for widget in (self.sidebar, self.sidebar_footer, self.sidebar_body, self.sidebar_canvas, self.sidebar_nav):
            widget.configure(bg=t["card"])
        self.sidebar_divider.configure(bg=t["line"])
        self.sidebar_scrollbar.set_theme(t["card"], t["line"], t["muted"], t["text"])
        self.status.configure(bg=t["card"], fg=t["muted"])
        for knopf in self._toggles:
            knopf.set_theme(t)
        for tip in self._tooltips:
            tip.roles = t
        self._build_nav()
        self._build_footer()
        if self.current:
            self._build_actions(self.registry.get(self.current))
        for ansicht in self._views.values():
            if callable(getattr(ansicht, "set_theme", None)):
                ansicht.set_theme(t)

    def bind_shortcuts(self, widget, platform):
        eintraege = []
        for workspace in self.registry.ordered():
            if workspace.shortcut:
                eintraege += app_host.primary_shortcuts(
                    workspace.shortcut, lambda _e, w=workspace.id: (self.show(w), "break")[1], platform)
        eintraege.append(("<Control-Tab>", lambda _e: (self.next(1), "break")[1], app_host.ALL))
        return app_host.bind_shortcuts(widget, eintraege, platform)

    # --- Abbau -------------------------------------------------------------------
    def close(self):
        if self._closed:
            return
        self._closed = True
        for ansicht in list(self._views.values()):
            _call(ansicht, "on_close")
            try:
                ansicht.destroy()
            except tk.TclError:
                pass
        self._views.clear()
        self.current = None
        for tip in self._tooltips:
            tip.detach()
        self._tooltips = []

    def _on_destroy(self, event):
        if event.widget is self:
            self.close()


def _call(widget, name):
    methode = getattr(widget, name, None)
    if callable(methode):
        methode()
