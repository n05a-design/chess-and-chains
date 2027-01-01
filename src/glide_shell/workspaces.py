# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 24: workspaces – navigation, views, sidebar and status for any host (Shell 0.15.0).

A host registers its product areas (Glide: lists and pages; STEPS: keyboard,
theory, library; Chess & Chains: board, games, training) as *workspaces*; the
shell provides the navigation sidebar, the view area, lazy view creation,
keyboard switching, a status line and orderly teardown. The shell knows no
product data model: a workspace is an id, a title and a factory.

Public interface:

- `Workspace(id, title, factory, group="", order=0, shortcut=None,
  keep_alive=True, actions=(), listed=True)` – `factory(master, host)` returns the view
  widget; `actions` are `(label, callback)` pairs offered in the toolbar of
  the view area. A view may define `on_show()`, `on_hide()` and `on_close()`.
  `listed=False` (Shell 0.24.0) keeps a workspace out of the navigation and of
  Ctrl+Tab; `show(id)` still opens it, for example from a menu or a card.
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
  sidebar_width=200, compact_width=56, toggle_in_actionbar=True,
  navigation_factory=None, show_actionbar=True, show_status=True)`;
  `navigation_factory(parent, host)` mounts an external domain navigation
  widget or adapter into `sidebar_nav` once and keeps it alive across state,
  theme and label changes (`on_sidebar_state`, `set_theme`, `set_labels`,
  `on_show_workspace`, `on_close`); `show_actionbar=False` and
  `show_status=False` let hosts keep their own header/status widgets.
  `set_labels(labels)` updates toggle/footer labels and forwards to the adapter.
  `Workspace.sidebar=False` hides the sidebar for a workspace that brings its own
  side panel (the toggle and the stored choice stay unchanged; `sidebar_applies()`);
  `sidebar_state` (effective), `sidebar_user_state`, `set_sidebar_state(state)`,
  `toggle_sidebar()`, `set_available_width(width)`,
  `set_sidebar_suppressed(suppressed)`, `make_sidebar_toggle(master)`.
  `labels` supplies visible texts (`collapse`, `hide`, `show`, `settings`).
  `Workspace.icon` is the glyph shown in `compact`.

Scrolling (Shell 0.15.0): `ScrollRouter.for_widget(widget).register(area)`
binds wheel, Button-4/5 and Tk 9 `<TouchpadScroll>` once on the toplevel tag
(every descendant carries it, also ones created later; no `bind_all`). The
nearest registered area scrolls; Text/Listbox/Treeview children and widgets
with their own wheel binding keep the event until they are already at their
scroll boundary before the event, so one turn never moves two containers.
Lifecycle: the toplevel; `close()` removes the bindings, areas unregister on
`<Destroy>`. Tk-free rules: `wheel_units`, `touchpad_vertical`,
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
from glide_shell.controls import ShellButton, SidebarSurface, Tooltip, _font

SIDEBAR_STATES = ("expanded", "compact", "hidden")
SIDEBAR_LABELS = {"collapse": "Collapse sidebar", "hide": "Hide sidebar", "show": "Show sidebar",
                  "settings": "Settings"}
SETTINGS_GLYPH = "\u2699"
TOGGLE_GLYPH = "\u25E7"
NAV_PAD = 8          # navigation row to sidebar edge
NAV_TEXT_INSET = 10  # row edge to its text; group headings share this axis (D115)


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


def _touchpad_horizontal(delta):
    """Horizontal pixels of a Tk 9 `<TouchpadScroll>` delta (signed high 16 bits)."""
    horizontal = (int(delta) >> 16) & 0xFFFF
    return horizontal - 0x10000 if horizontal >= 0x8000 else horizontal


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


def _supported_sequences(widget, sequences):
    """The sequences this Tk knows, e.g. `<TouchpadScroll>` only from Tk 9 on.

    Tried with a plain Tcl script first: tkinter creates the Tcl command before
    it binds, so a rejected `bind_class` would leave a command behind that keeps
    its callback, and with it the toplevel, alive. (`bind tag sequence` without
    a script does not report unknown events.)
    """
    supported = []
    for sequence in sequences:
        try:
            widget.tk.call("bind", "_shell_sequence_probe", sequence, "#")
            widget.tk.call("bind", "_shell_sequence_probe", sequence, "")
        except tk.TclError:
            continue
        supported.append(sequence)
    return tuple(supported)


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
        self._probe_tag = f"_shell_scroll_pre_{id(self)}"
        self._probe_bindings = []
        self._probed = {}
        self._pre_scroll = None
        sequences = _supported_sequences(toplevel, WHEEL_SEQUENCES)
        for sequence in sequences:
            funcid = toplevel.bind_class(
                self._probe_tag, sequence, lambda e, s=sequence: self._on_pre_scroll(e, s)
            )
            self._probe_bindings.append((sequence, funcid))
        for sequence in ("<Map>", "<Enter>", "<FocusIn>"):
            self._bindings.append((sequence, toplevel.bind(sequence, self._on_discover, add="+")))
        for sequence in sequences:
            handler = self._on_touchpad if sequence == "<TouchpadScroll>" else self._on_wheel
            self._bindings.append((sequence, toplevel.bind(sequence, handler, add="+")))
        self._destroy_id = toplevel.bind("<Destroy>", self._on_destroy, add="+")
        self.closed = False
        self._scan_native(toplevel)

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
        self._scan_native(area)

    def unregister(self, area):
        self._areas.pop(str(area), None)
        self._rests.pop(str(area), None)

    def areas(self):
        return list(self._areas)

    def _forget(self, event, key):
        if str(event.widget) == key:
            self._areas.pop(key, None)
            self._rests.pop(key, None)

    def _scan_native(self, root_widget):
        stack = [root_widget]
        while stack:
            current = stack.pop()
            self._attach_probe(current)
            try:
                stack.extend(current.winfo_children())
            except tk.TclError:
                continue

    def _on_discover(self, event):
        if not self.closed and getattr(event, "widget", None) is not None:
            self._attach_probe(event.widget)

    def _attach_probe(self, widget):
        if self.closed or widget is None:
            return
        if isinstance(widget, str):
            try:
                widget = self.toplevel.nametowidget(widget)
            except (KeyError, tk.TclError):
                return
        try:
            wclass = widget.winfo_class()
        except tk.TclError:
            return
        if wclass not in NATIVE_SCROLL_CLASSES:
            return
        tags = list(_bindtags(widget))
        if not tags or wclass not in tags:
            return
        if self._probe_tag in tags:
            self._probed[str(widget)] = widget
            return
        top = str(self.toplevel)
        class_idx = tags.index(wclass)
        top_idx = tags.index(top) if top in tags else len(tags)
        if class_idx >= top_idx:
            return
        tags.insert(class_idx, self._probe_tag)
        try:
            widget.bindtags(tuple(tags))
        except tk.TclError:
            return
        self._probed[str(widget)] = widget

    def _on_pre_scroll(self, event, sequence):
        if self.closed or getattr(event, "widget", None) is None:
            return None
        widget = event.widget
        if isinstance(widget, str):
            try:
                widget = self.toplevel.nametowidget(widget)
            except (KeyError, tk.TclError):
                return None
        self._pre_scroll = (str(widget), sequence, _yview_of(widget))
        return None

    def close(self):
        if self.closed:
            return
        self.closed = True
        for sequence, funcid in self._bindings:
            try:
                self.toplevel.unbind(sequence, funcid)
            except tk.TclError:
                pass
        for sequence, funcid in self._probe_bindings:
            try:
                self.toplevel.unbind_class(self._probe_tag, sequence)
            except tk.TclError:
                pass
            try:
                self.toplevel._root().deletecommand(funcid)
            except (tk.TclError, AttributeError):
                pass
        for widget in list(self._probed.values()):
            try:
                if widget.winfo_exists():
                    tags = tuple(tag for tag in _bindtags(widget) if tag != self._probe_tag)
                    widget.bindtags(tags)
            except tk.TclError:
                pass
        try:
            self.toplevel.unbind("<Destroy>", self._destroy_id)
        except tk.TclError:
            pass
        self._bindings, self._probe_bindings, self._probed, self._pre_scroll, self._areas, self._rests = (
            [], [], {}, None, {}, {}
        )
        if getattr(self.toplevel, "_shell_scroll_router", None) is self:
            self.toplevel._shell_scroll_router = None

    def _on_destroy(self, event):
        if event.widget is self.toplevel:
            self.close()
        else:
            self._probed.pop(str(event.widget), None)

    def _on_touchpad(self, event):
        raw = _number(getattr(event, "delta", 0))
        vertical = touchpad_vertical(raw)
        horizontal = _touchpad_horizontal(raw)
        if not vertical or (horizontal and abs(horizontal) >= abs(vertical)):
            self._pre_scroll = None
            return None
        return self._route(event.widget, -vertical / TOUCHPAD_PIXELS_PER_UNIT, "<TouchpadScroll>")

    def _on_wheel(self, event):
        if _number(getattr(event, "state", 0)) & _SHIFT:
            self._pre_scroll = None
            return None
        num = getattr(event, "num", None)
        num = num if num in (4, 5) else None
        delta = 0 if num else _number(getattr(event, "delta", 0))
        sequence = "<Button-4>" if num == 4 else "<Button-5>" if num == 5 else "<MouseWheel>"
        return self._route(event.widget, wheel_units(num, delta, self.windowing, self.tk_major), sequence)

    def route(self, widget, units):
        """Scroll the nearest area above `widget`; returns "break" when handled."""
        return self._route(widget, units, None)

    def _route(self, widget, units, sequence):
        pre = self._pre_scroll
        self._pre_scroll = None
        if isinstance(widget, str):
            try:
                widget = self.toplevel.nametowidget(widget)
            except (KeyError, tk.TclError):
                return None
        if not units:
            return None
        direction = 1 if units > 0 else -1
        if _delivered_own_binding(widget, self.toplevel, sequence, ignore_tags=(self._probe_tag,)):
            return None
        if sequence is not None and _native_class_bound(widget, self.toplevel, sequence):
            before = pre[2] if (pre is not None and pre[0] == str(widget) and pre[1] == sequence) else None
            if before is not None:
                after = _yview_of(widget)
                if _yview_can_scroll(before, direction) or (after is not None and after != before):
                    return "break"
            elif _can_scroll(widget, direction):
                return "break"
            current = widget.master
        else:
            current = widget
        while current is not None:
            key = str(current)
            scroll = self._areas.get(key)
            if scroll is not None:
                steps = self._rests[key].take(units)
                if steps:
                    scroll(steps)
                return "break"
            if current is self.toplevel:
                break
            if sequence is None and current is widget and current.winfo_class() in NATIVE_SCROLL_CLASSES and _can_scroll(current, direction):
                return "break"
            current = current.master
        return None


def _yview_scroller(widget):
    def scroll(steps):
        if steps and _can_scroll(widget, 1 if steps > 0 else -1):
            widget.yview_scroll(steps, "units")
    return scroll


def _yview_of(widget):
    try:
        first, last = widget.yview()
        return (float(first), float(last))
    except (tk.TclError, AttributeError, ValueError, TypeError):
        return None


def _yview_can_scroll(view, direction):
    if view is None:
        return False
    return view[0] > 0.0 if direction < 0 else view[1] < 1.0


def _can_scroll(widget, direction):
    return _yview_can_scroll(_yview_of(widget), direction)


def _bindtags(widget):
    try:
        return widget.tk.splitlist(widget.tk.call("bindtags", str(widget)))
    except tk.TclError:
        return ()


def _tag_has_binding(widget, tag, sequence):
    try:
        return bool(str(widget.tk.call("bind", tag, sequence)).strip())
    except tk.TclError:
        return False


def _delivered_own_binding(widget, toplevel, sequence=None, ignore_tags=()):
    top = str(toplevel)
    wclass = widget.winfo_class()
    sequences = (sequence,) if sequence is not None else WHEEL_SEQUENCES
    for tag in _bindtags(widget):
        if tag == top or tag == "all":
            break
        if tag == wclass or tag in ignore_tags:
            continue
        if any(_tag_has_binding(widget, tag, seq) for seq in sequences):
            return True
    return False


def _native_class_bound(widget, toplevel, sequence):
    wclass = widget.winfo_class()
    if wclass not in NATIVE_SCROLL_CLASSES:
        return False
    top = str(toplevel)
    for tag in _bindtags(widget):
        if tag == top or tag == "all":
            return False
        if tag == wclass:
            return _tag_has_binding(widget, wclass, sequence)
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
    listed: bool = True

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
        """Listed workspaces by group, as the navigation shows them."""
        ergebnis = {}
        for workspace in self.ordered():
            if workspace.listed:
                ergebnis.setdefault(workspace.group, []).append(workspace)
        return ergebnis

    def neighbour(self, workspace_id, step=1):
        """Next listed workspace; from an unlisted one, the first or last listed."""
        ids = [w.id for w in self.ordered() if w.listed]
        if workspace_id not in ids:
            return (ids[0] if step > 0 else ids[-1]) if ids else workspace_id
        return ids[(ids.index(workspace_id) + step) % len(ids)]

    def __len__(self):
        return len(self._items)


class WorkspaceHost(tk.Frame):
    """Sidebar navigation, view area and status line for registered workspaces."""

    def __init__(self, master, registry, roles, on_change=None, on_error=None, font=None, *,
                 sidebar_state="expanded", on_sidebar_state=None, on_settings=None, labels=None,
                 compact_below=0, hide_below=0, sidebar_width=200, compact_width=56,
                 toggle_in_actionbar=True, sidebar_radius=12, sidebar_minimum_pad_y=2, sidebar_end_gap=0,
                 navigation_factory=None, show_actionbar=True, show_status=True, settings_button_factory=None):
        self.roles = color_roles.complete(roles)
        super().__init__(master, bg=self.roles["bg"])
        self.registry, self.on_change, self.on_error = registry, on_change, on_error
        self.font = _font(self, font, 10)
        self.current = None
        self._views = {}
        self._closed = False
        self.labels = dict(SIDEBAR_LABELS, **(labels or {}))
        self.on_settings, self.on_sidebar_state = on_settings, on_sidebar_state
        self._settings_button_factory = settings_button_factory
        self.compact_below, self.hide_below = int(compact_below), int(hide_below)
        self.sidebar_width, self.compact_width = int(sidebar_width), int(compact_width)
        self.sidebar_user_state = migrate_sidebar_state(stored=sidebar_state)
        self._available_width = None
        self._sidebar_suppressed = False
        self.sidebar_state = self.sidebar_user_state
        self._toggles = []
        self._tooltips = []
        self.navigation = None
        self._nav_state = None
        self.show_actionbar = bool(show_actionbar)
        self.show_status = bool(show_status)

        self.sidebar = SidebarSurface(self, background=self.roles["bg"], fill=self.roles["card"],
                                      outline=self.roles["line"], radius=sidebar_radius, width=self.sidebar_width,
                                      shadow=self.roles.get("card_shadow"), minimum_pad_y=sidebar_minimum_pad_y)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        # Footer first, so it keeps its place at the bottom while the middle scrolls.
        self.sidebar_footer = tk.Frame(self.sidebar, bg=self.roles["card"])
        self.sidebar_footer.pack(side="bottom", fill="x")
        self.sidebar_divider = tk.Frame(self.sidebar, bg=self.roles["line"], height=1)
        self.sidebar_body = tk.Frame(self.sidebar, bg=self.roles["card"])
        self.sidebar_body.pack(side="top", fill="both", expand=True)
        # Optional gap between the last navigation row and the divider above the footer
        # (default 0 keeps the layout of existing hosts unchanged).
        self.sidebar_end_gap = tk.Frame(self.sidebar_body, bg=self.roles["card"], height=max(0, int(sidebar_end_gap)))
        if sidebar_end_gap:
            self.sidebar_end_gap.pack(side="bottom", fill="x")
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
        self.sidebar_canvas.bind("<Map>", self._restore_nav_map, add="+")
        self.sidebar_nav.bind("<Configure>", self._nav_resized, add="+")
        self.settings_button = None

        self._right_container = self._build_right_area()
        self.nav_buttons = {}
        self.sidebar_toggle = (self.make_sidebar_toggle(self.actionbar)
                               if toggle_in_actionbar and self.show_actionbar else None)
        if self.sidebar_toggle is not None:
            self.sidebar_toggle.pack(side="left", padx=(8, 0), pady=4)
        ScrollRouter.for_widget(self).register(self.sidebar_canvas)
        self._mount_navigation(navigation_factory)
        self._build_nav()
        self._apply_sidebar()
        self._sync_actionbar()
        self.bind("<Configure>", self._on_resize, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _build_right_area(self):
        if self.show_actionbar or self.show_status:
            rechts = tk.Frame(self, bg=self.roles["bg"])
            rechts.pack(side="left", fill="both", expand=True)
            self.actionbar = tk.Frame(rechts, bg=self.roles["bg"])
            if self.show_actionbar:
                self.actionbar.pack(side="top", fill="x")
            self.area = tk.Frame(rechts, bg=self.roles["bg"])
            self.area.pack(side="top", fill="both", expand=True)
            self.status = tk.Label(rechts, text="", anchor="w", bg=self.roles["card"], fg=self.roles["muted"],
                                   font=self.font, padx=8, pady=3)
            if self.show_status:
                self.status.pack(side="bottom", fill="x")
            return rechts
        self.area = tk.Frame(self, bg=self.roles["bg"])
        self.area.pack(side="left", fill="both", expand=True)
        self.actionbar = tk.Frame(self, bg=self.roles["bg"])
        self.status = tk.Label(self, text="", anchor="w", bg=self.roles["card"], fg=self.roles["muted"],
                               font=self.font, padx=8, pady=3)
        return self.area

    def _mount_navigation(self, navigation_factory):
        if navigation_factory is None:
            return
        if not callable(navigation_factory):
            raise TypeError("navigation_factory must be callable")
        nav = navigation_factory(self.sidebar_nav, self)
        self.navigation = nav
        widget = getattr(nav, "widget", nav)
        if isinstance(widget, tk.Misc) and not widget.winfo_manager():
            widget.pack(fill="both", expand=True)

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
        if persist and callable(self.on_sidebar_state):
            if self.on_sidebar_state(state) is False:
                return self.sidebar_state
        self.sidebar_user_state = state
        self._apply_sidebar()
        return self.sidebar_state

    def set_sidebar_radius(self, radius):
        """Apply the host's current shared card radius without rebuilding navigation."""
        self.sidebar.set_radius(radius)

    def set_available_width(self, width):
        """Responsive narrowing; the stored user choice stays untouched."""
        self._available_width = width
        self._apply_sidebar()
        return self.sidebar_state

    def set_sidebar_suppressed(self, suppressed):
        """Temporarily force the sidebar hidden without changing the stored user state."""
        self._sidebar_suppressed = bool(suppressed)
        self._apply_sidebar()
        return self.sidebar_state

    def _on_resize(self, event):
        if event.widget is self and (self.compact_below or self.hide_below):
            neu = (
                "hidden"
                if not self.sidebar_applies()
                else effective_sidebar_state(self.sidebar_user_state, event.width, self.compact_below, self.hide_below)
            )
            if neu != self.sidebar_state:
                self.set_available_width(event.width)
            else:
                self._available_width = event.width

    def sidebar_applies(self):
        """False while suppressed or the current workspace brings its own side panel (`Workspace.sidebar`)."""
        if self._sidebar_suppressed:
            return False
        try:
            return self.current is None or bool(self.registry.get(self.current).sidebar)
        except KeyError:
            return True

    def _apply_sidebar(self):
        gewuenscht = effective_sidebar_state(self.sidebar_user_state, self._available_width,
                                             self.compact_below, self.hide_below)
        state = "hidden" if (gewuenscht == "hidden" or not self.sidebar_applies()) else gewuenscht
        self.sidebar_state = state
        if state == "hidden":
            fokus = self.focus_get() if self.winfo_exists() else None
            self.sidebar.pack_forget()
            if self.navigation is not None:
                _call(self.navigation, "on_sidebar_state", "hidden")
                self._nav_state = "hidden"
            if fokus is not None and (str(fokus) == str(self.sidebar) or str(fokus).startswith(str(self.sidebar) + ".")):
                ziel = next((k for k in self._toggles if k.winfo_ismapped() and self.sidebar_applies()), self.area)
                ziel.focus_set()
        else:
            self.sidebar.configure(width=self.sidebar_width if state == "expanded" else self.compact_width)
            if not self.sidebar.winfo_manager():
                self.sidebar.pack(side="left", fill="y", before=self._right_container)
            if getattr(self, "_built_state", None) != state:
                self._build_nav()
                self._build_footer()
                self._built_state = state
            elif self.navigation is not None and getattr(self, "_nav_state", None) != state:
                _call(self.navigation, "on_sidebar_state", state)
                self._nav_state = state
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

    def _restore_nav_map(self, _event=None):
        """Force Tk canvas window item remapping when the canvas maps at unchanged size."""
        if self._closed or self.sidebar_state == "hidden":
            return
        try:
            if not self.sidebar_canvas.winfo_exists():
                return
            breite = self.sidebar_canvas.winfo_width()
            if breite > 1:
                self.sidebar_canvas.itemconfigure(self._nav_window, width=breite)
            else:
                self.sidebar_canvas.itemconfigure(self._nav_window, state="normal")
            self._nav_resized()
        except tk.TclError:
            pass

    def _nav_resized(self, _event=None):
        self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox(self._nav_window))

    def _reveal_nav(self, widget):
        try:
            top = widget.winfo_y()
            bottom = top + widget.winfo_height()
            sicht = self.sidebar_canvas.canvasy(0)
            hoehe = self.sidebar_canvas.winfo_height()
            gesamt = max(1, self.sidebar_nav.winfo_height())
            # Canvas rounds to the nearest scroll increment. Round outwards
            # so that the focused edge cannot land outside the viewport.
            step = max(1, int(self.sidebar_canvas.cget("yscrollincrement")))
            if top < sicht:
                self.sidebar_canvas.yview_moveto((top // step * step) / gesamt)
            elif bottom > sicht + hoehe:
                target = (bottom - hoehe + step - 1) // step * step
                self.sidebar_canvas.yview_moveto(target / gesamt)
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
        self.sidebar_divider.pack(side="bottom", fill="x", after=self.sidebar_footer)
        if self._settings_button_factory is not None:
            knopf = self._settings_button_factory(self.sidebar_footer, self)
        elif self.sidebar_state == "compact":
            knopf = ShellButton(self.sidebar_footer, SETTINGS_GLYPH, self.on_settings, self.roles, variant="quiet",
                                icon=True, font=self.font)
            knopf.pack(pady=8)
        else:
            knopf = ShellButton(self.sidebar_footer, f"{SETTINGS_GLYPH}  {self.labels['settings']}",
                                self.on_settings, self.roles, variant="quiet",
                                width=self.sidebar_width - 16, font=self.font, text_anchor="w")
            knopf.pack(fill="x", padx=8, pady=8, anchor="w")
        tooltip_text = getattr(knopf, "tooltip_text", lambda: self.labels["settings"])
        self._tooltips.append(Tooltip(knopf, tooltip_text, self.roles))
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

    def set_labels(self, labels):
        """Update visible sidebar toggle/footer labels and forward to external navigation."""
        self.labels = dict(SIDEBAR_LABELS, **(labels or {}))
        if self.sidebar_state != "hidden":
            self._build_footer()
        else:
            self._built_state = None
        if self.navigation is not None:
            _call(self.navigation, "set_labels", dict(self.labels))

    def _build_nav(self):
        if self.navigation is not None:
            _call(self.navigation, "on_sidebar_state", self.sidebar_state)
            self._nav_state = self.sidebar_state
            return
        for kind in self.sidebar_nav.winfo_children():
            kind.destroy()
        self._prune_tooltips()
        self.nav_buttons = {}
        kompakt = self.sidebar_state == "compact"
        for gruppe, eintraege in self.registry.groups().items():
            if gruppe and not kompakt:
                tk.Label(self.sidebar_nav, text=gruppe, anchor="w", bg=self.roles["card"], fg=self.roles["muted"],
                         font=self.font, padx=0, bd=0).pack(fill="x", padx=(NAV_PAD + NAV_TEXT_INSET, NAV_PAD),
                                                           pady=(10, 2))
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
                                        self.roles, variant="quiet", width=self.sidebar_width - 2 * NAV_PAD,
                                        font=self.font, text_anchor="w", text_inset=NAV_TEXT_INSET)
                    knopf.pack(fill="x", padx=NAV_PAD, pady=1, anchor="w")
                    self._tooltips.append(Tooltip(knopf, workspace.title, self.roles))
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
                if alt is not self.area:
                    alt.pack_forget()
                    if not self.registry.get(vorher).keep_alive:
                        _call(alt, "on_close")
                        alt.destroy()
                        del self._views[vorher]
        if ansicht is not self.area:
            ansicht.pack(fill="both", expand=True)
        self.current = workspace_id
        self._apply_sidebar()
        self._build_actions(workspace)
        _call(ansicht, "on_show")
        self._mark_current()
        if self.navigation is not None:
            _call(self.navigation, "on_show_workspace", workspace_id)
        if callable(self.on_change):
            self.on_change(workspace_id)
        return ansicht

    def next(self, step=1):
        if not len(self.registry):
            return None
        return self.show(self.registry.neighbour(self.current, step if self.current else 1))

    def _sync_actionbar(self):
        """Keep an empty actionbar unmapped so it claims zero vertical height."""
        if not (self.show_actionbar or self.show_status):
            return
        if self.show_actionbar and self.actionbar.winfo_children():
            if not self.actionbar.winfo_manager():
                self.actionbar.pack(side="top", fill="x", before=self.area)
        elif self.actionbar.winfo_manager():
            self.actionbar.pack_forget()

    def _build_actions(self, workspace):
        for kind in self.actionbar.winfo_children():
            if kind not in self._toggles:
                kind.destroy()
        for label, callback in workspace.actions:
            ShellButton(self.actionbar, label, callback, self.roles, size="small", font=self.font).pack(
                side="left", padx=(8, 0), pady=4)
        self._sync_actionbar()

    # --- Status, Theme, Kürzel -------------------------------------------------
    def set_status(self, text):
        self.status.configure(text=str(text))

    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        t = self.roles
        for widget in (self, self.area, self.actionbar, self._right_container):
            widget.configure(bg=t["bg"])
        self.sidebar.set_surface(t["bg"], t["card"], t["line"], t.get("card_shadow"))
        for widget in (self.sidebar_footer, self.sidebar_body, self.sidebar_end_gap, self.sidebar_canvas, self.sidebar_nav):
            widget.configure(bg=t["card"])
        self.sidebar_divider.configure(bg=t["line"])
        self.sidebar_scrollbar.set_theme(t["card"], t["line"], t["muted"], t["text"])
        self.status.configure(bg=t["card"], fg=t["muted"])
        for knopf in self._toggles:
            knopf.set_theme(t)
        for tip in self._tooltips:
            tip.roles = t
        if self.sidebar_state != "hidden":
            self._build_nav()
            self._build_footer()
            self._built_state = self.sidebar_state
        else:
            self._built_state = None
        if self.navigation is not None:
            _call(self.navigation, "set_theme", t)
        if self.current:
            self._build_actions(self.registry.get(self.current))
        else:
            self._sync_actionbar()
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
        if self.navigation is not None:
            _call(self.navigation, "on_close")
            self.navigation = None
        for ansicht in list(self._views.values()):
            _call(ansicht, "on_close")
            if ansicht is not self.area:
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


def _call(widget, name, *args):
    methode = getattr(widget, name, None)
    if callable(methode):
        methode(*args)
