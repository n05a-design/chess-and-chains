# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 23: general controls – button, search field, tooltip, toolbar, header card.

Closes the gap the portable design contract listed as "not yet in the shell"
(§5.6): general buttons, search fields, tooltips and toolbars. Colours come
from a role dictionary (`color_roles`), fonts from the host's font provider
(`custom_controls.set_font_provider`) or an explicit `font`; timers run in the
widget's `AfterScope`, so nothing fires after a widget is destroyed.

Public interface:

- `ShellButton(master, text, command, roles, variant="secondary",
  size="medium", icon=False, font=None, width=None)` – canvas button with
  hover, pressed, focus ring and disabled state; Space and Return invoke it.
  Variants `primary`, `secondary`, `danger`, `quiet`; sizes `small` (28 px),
  `medium` (34 px), `large` (42 px); `icon=True` makes it square (B15: fixed
  outer size, visible focus). Methods: `invoke()`, `set_theme(roles)`,
  `set_text(text)`, `set_enabled(flag)`, `enabled`.
- `SearchField(master, roles, placeholder="", on_change=None, on_submit=None,
  delay_ms=150, font=None)` – entry with placeholder, clear button and
  debounced `on_change(text)`; Escape clears, Return calls `on_submit(text)`.
  Methods: `get()`, `set(text, notify=True)`, `clear()`, `focus_entry()`,
  `set_theme(roles)`.
- `Tooltip(widget, text, roles, delay_ms=500, font=None)` – text or callable
  shown after the delay; hides on leave, click, focus loss and destroy.
  `attach_tooltip(...)` is a shortcut; `Tooltip.detach()` removes the bindings.
- `Toolbar(master, roles, wrap=True)` – groups of buttons with separators;
  `add_group(name)` -> `ToolGroup` with `add_button(text, command, **kw)`.
  With `wrap=True` groups flow onto further rows when the toolbar is narrower
  than their combined width (responsive). `set_theme(roles)` updates all.
- `HeaderCard(master, roles, radius, padding_x, padding_y)` – one semantic
  surface with identity, compact-identity and tools slots; unused rows take
  no space. The host supplies its card geometry and row contents.

Required colour roles: `card`, `bg`, `text`, `muted`, `line`, `hover`,
`input`, `input_border`, `placeholder`, `ui_accent`, `selection_text`,
`delete`; `focus` and `disabled` fall back as in `color_roles.complete`.
"""
from __future__ import annotations

import tkinter as tk

from glide_shell import custom_controls, color_roles, design_contract, text_fit, window_lifetime

SIZES = {
    "small": design_contract.value("control.min_target"),
    "medium": design_contract.value("control.button"),
    "large": design_contract.value("control.field"),
}
VARIANTS = ("primary", "secondary", "danger", "quiet")


def _font(widget, font, size=10):
    return font if font is not None else custom_controls._default_font(size, widget)


def parent_surface(widget):
    """Visible surface colour of a container: tk `bg`, ttk style background or None.

    A canvas button paints its corners in the canvas background. Taking that
    colour from the actual parent (not from the `card` role) keeps rounded
    buttons free of rectangular patches on window, toolbar and sidebar surfaces.
    """
    if widget is None:
        return None
    try:
        return str(widget.cget("bg")) or None
    except (tk.TclError, AttributeError):
        pass
    try:
        from tkinter import ttk
        style = str(widget.cget("style")) or str(widget.winfo_class())
        return str(ttk.Style(widget).lookup(style, "background")) or None
    except (tk.TclError, AttributeError):
        return None


def card_action_surface(widget):
    """Accent surface set by the nearest card. A neutral card stops inheritance."""
    while widget is not None:
        if hasattr(widget, "_glide_action_surface"):
            return widget._glide_action_surface
        widget = getattr(widget, "master", None)
    return None


class ShellButton(tk.Canvas):
    """Themed canvas button (see module docstring)."""

    def __init__(self, master, text, command, roles, variant="secondary", size="medium",
                 icon=False, font=None, width=None, *, text_anchor="center", text_inset=10):
        if variant not in VARIANTS:
            raise ValueError(f"variant must be one of {VARIANTS}")
        if size not in SIZES:
            raise ValueError(f"size must be one of {tuple(SIZES)}")
        self.roles = color_roles.complete(roles)
        hoehe = SIZES[size]
        super().__init__(master, height=hoehe, width=width or hoehe, highlightthickness=0, bd=0,
                         bg=self._surface(master), takefocus=1, cursor="hand2")
        self.text, self.command, self.variant, self.icon = str(text), command, variant, bool(icon)
        self.font = _font(self, font, 11 if icon else 10)
        self.fixed_width = width
        if text_anchor not in ("center", "w"):
            raise ValueError("text_anchor must be center or w")
        if isinstance(text_inset, bool) or not isinstance(text_inset, int) or text_inset < 0:
            raise ValueError("text_inset must be a non-negative integer")
        self.text_anchor = text_anchor
        self.text_inset = text_inset
        self.enabled = True
        self.hovered = self.pressed = self.focused = False
        for sequence, handler in (("<Enter>", self._enter), ("<Leave>", self._leave),
                                  ("<ButtonPress-1>", self._press), ("<ButtonRelease-1>", self._release),
                                  ("<FocusIn>", self._focus_in), ("<FocusOut>", self._focus_out),
                                  ("<KeyPress-space>", self._key), ("<Return>", self._key),
                                  ("<Configure>", lambda _e: self._draw())):
            self.bind(sequence, handler, add="+")
        self._fit()
        self._draw()

    # --- Zustand ---------------------------------------------------------------
    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        self.configure(bg=self._surface(self.master))
        self._draw()

    def set_text(self, text):
        self.text = str(text)
        self._fit()
        self._draw()

    def set_enabled(self, flag):
        self.enabled = bool(flag)
        self.configure(cursor="hand2" if self.enabled else "arrow", takefocus=1 if self.enabled else 0)
        self._draw()

    def invoke(self):
        if self.enabled and callable(self.command):
            return self.command()
        return None

    def _action_surface(self, parent):
        return card_action_surface(parent) or self.roles.get("action_surface")

    def _surface(self, parent):
        """Colour behind the rounded shape: accent card, else the real parent surface."""
        return self._action_surface(parent) or parent_surface(parent) or self.roles["card"]

    def _card_action_colors(self):
        surface = self._action_surface(self.master)
        if surface and self.enabled and not self.icon and self.variant in {"primary", "secondary"}:
            return color_roles.card_action_colors(surface, primary=self.variant == "primary")
        return None

    # --- Ereignisse ------------------------------------------------------------
    def _enter(self, _e=None):
        self.hovered = True
        self._draw()

    def _leave(self, _e=None):
        self.hovered = self.pressed = False
        self._draw()

    def _press(self, _e=None):
        if self.enabled:
            self.pressed = True
            self.focus_set()
            self._draw()

    def _release(self, event=None):
        war = self.pressed
        self.pressed = False
        self._draw()
        inside = event is None or (0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height())
        if war and inside:
            self.invoke()

    def _key(self, _e=None):
        self.invoke()
        return "break"

    def _focus_in(self, _e=None):
        self.focused = True
        self._draw()

    def _focus_out(self, _e=None):
        self.focused = False
        self._draw()

    # --- Zeichnen --------------------------------------------------------------
    def _fit(self):
        if self.icon or self.fixed_width:
            return
        try:
            breite = custom_controls._font_obj(self, self.font).measure(self.text)
        except tk.TclError:
            breite = 8 * len(self.text)
        self.configure(width=max(int(self["height"]) * 2, breite + 28))

    def colours(self):
        """(fill, outline, text) for the current state; public for tests and hosts."""
        t = self.roles
        if not self.enabled:
            return self._surface(self.master), t["line"], t["disabled"]
        palette = self._card_action_colors()
        if palette:
            fill = palette.pressed if self.pressed else palette.hover if self.hovered else palette.fill
            return fill, fill, palette.text
        if self.variant == "primary":
            fill = t["ui_accent"]
            return fill, fill, t["on_accent"]
        if self.variant == "danger":
            return (t["delete"], t["delete"], t["on_accent"]) if self.hovered or self.pressed else (t["card"], t["delete"], t["delete"])
        if self.variant == "quiet":
            # On an accent card quiet keeps the card pill (contrast contract, Bento 0.5.7);
            # elsewhere it rests on its real parent surface without a patch.
            rest = t["card"] if self._action_surface(self.master) else self._surface(self.master)
            return (t["hover"] if self.hovered or self.pressed else rest), (t["hover"] if self.hovered else rest), t["text"]
        return (t["hover"] if self.hovered or self.pressed else t["card"]), t["input_border"], t["text"]

    def _draw(self):
        try:
            self.delete("all")
            w = self.winfo_width() if self.winfo_width() > 1 else int(self["width"])
            h = self.winfo_height() if self.winfo_height() > 1 else int(self["height"])
            fill, outline, ink = self.colours()
            surface = self._surface(self.master)
            if self.cget("bg") != surface:
                self.configure(bg=surface)
            radius = max(0, min(10, (min(w, h) - 2) // 2))
            versatz = 1 if self.pressed else 0
            self.create_polygon(custom_controls.rounded_rect_points(1, 1 + versatz, w - 2, h - 2, radius),
                                smooth=True, fill=fill, outline=outline, width=1)
            if self.focused and self.enabled and min(w, h) >= 7:
                # Draw inside the button: the 2px stroke must not be clipped.
                # The ordinary focus role can equal the primary button fill.
                palette = self._card_action_colors()
                focus = palette.focus if palette else self.roles["focus"]
                if color_roles.contrast_ratio(focus, fill) < 3.0:
                    focus = ink
                    if color_roles.contrast_ratio(focus, fill) < 3.0:
                        focus = max(("#000000", "#FFFFFF"),
                                    key=lambda colour: color_roles.contrast_ratio(colour, fill))
                inset = min(4, (min(w, h) - 3) // 2)
                inner_radius = max(0, min(radius - inset + 1,
                                           (min(w, h) - 1 - 2 * inset) // 2))
                self.create_polygon(custom_controls.rounded_rect_points(
                    inset, inset, w - inset - 1, h - inset - 1, inner_radius),
                    smooth=True, fill="", outline=focus, width=2, tags=("focus",))
            if self.text_anchor == "w" and not self.icon:
                # Preserve the full logical text; only the painted caption is fitted.
                measure = custom_controls._font_obj(self, self.font).measure
                inset = min(self.text_inset, max(0, w // 2))
                caption = text_fit.fit(self.text, measure, max(0, w - 2*inset))
                self.create_text(inset, h // 2 + versatz, text=caption, anchor="w", fill=ink, font=self.font)
            else:
                self.create_text(w // 2, h // 2 + versatz, text=self.text, fill=ink, font=self.font)
        except tk.TclError:
            pass


FIELD_TEXT_INSET = design_contract.value("inset.field")[0]
FORM_FIELD_MIN_HEIGHT = design_contract.value("control.field")


def single_line_height(master, font):
    """Standard form-field height, with room for enlarged native fonts."""
    linespace = custom_controls._font_obj(master, font).metrics("linespace")
    return max(FORM_FIELD_MIN_HEIGHT, linespace + 18)


def padded_entry(master, *, widget_type=tk.Entry, font, **options):
    """Return a real editable Tk widget with a separate padded field surface.

    Pack/grid ``entry.field_frame`` in the host, not the inner editor. The
    inner widget keeps native selection, validation, focus, IME and bindings.
    """
    background = options["bg"]
    border = options.get("highlightbackground", background)
    focus = options.get("highlightcolor", border)
    frame = tk.Frame(master, bg=background, bd=0, highlightthickness=1,
                     highlightbackground=border, highlightcolor=border, takefocus=0)
    options.update(bd=0, relief="flat", highlightthickness=0, font=font)
    options.setdefault("takefocus", True)
    entry = widget_type(frame, **options)
    frame.configure(width=entry.winfo_reqwidth() + 2 * (FIELD_TEXT_INSET + 1),
                    height=single_line_height(entry, font))
    frame.pack_propagate(False)
    entry.pack(fill="x", expand=True, padx=FIELD_TEXT_INSET)
    entry.field_frame = frame
    entry.bind("<FocusIn>", lambda _e: frame.configure(highlightbackground=focus), add="+")
    entry.bind("<FocusOut>", lambda _e: frame.configure(highlightbackground=border), add="+")
    frame.bind("<Button-1>", lambda _e: entry.focus_set(), add="+")
    return entry


class SearchField(tk.Frame):
    """Entry with placeholder, clear button and debounced change callback."""

    def __init__(self, master, roles, placeholder="", on_change=None, on_submit=None, delay_ms=150, font=None):
        self.roles = color_roles.complete(roles)
        super().__init__(master, bg=self.roles["input"], highlightthickness=1,
                         highlightbackground=self.roles["input_border"], highlightcolor=self.roles["focus"])
        self.placeholder, self.on_change, self.on_submit, self.delay_ms = placeholder, on_change, on_submit, int(delay_ms)
        self.scope = window_lifetime.scope_for(self)
        self._job = None
        self.variable = tk.StringVar(self)
        schrift = _font(self, font, 10)
        self.entry = tk.Entry(self, textvariable=self.variable, relief="flat", bd=0, font=schrift,
                              bg=self.roles["input"], fg=self.roles["text"], insertbackground=self.roles["text"])
        self.entry.pack(side="left", fill="x", expand=True, padx=(FIELD_TEXT_INSET, 2), pady=5)
        self.hint = tk.Label(self, text=placeholder, font=schrift, bg=self.roles["input"], fg=self.roles["placeholder"])
        self.hint.bind("<Button-1>", lambda _e: self.focus_entry())
        self.clear_button = ShellButton(self, "×", self.clear, self.roles, variant="quiet", size="small", icon=True)
        self.clear_button.configure(bg=self.roles["input"])
        self._write_trace = self.variable.trace_add("write", self._changed)
        self.bind("<Destroy>", self._dispose_search, add="+")
        self.entry.bind("<Escape>", lambda _e: (self.clear(), "break")[1])
        self.entry.bind("<Return>", self._submit)
        self.entry.bind("<FocusIn>", lambda _e: self._update_hint(), add="+")
        self.entry.bind("<FocusOut>", lambda _e: self._update_hint(), add="+")
        self._update_hint()

    def _dispose_search(self, event):
        if event.widget is self and self._write_trace is not None:
            self.variable.trace_remove("write", self._write_trace)
            self._write_trace = None
            self._job = None

    def get(self):
        return self.variable.get()

    def set(self, text, notify=True):
        self._silent = not notify
        try:
            self.variable.set(text)
        finally:
            self._silent = False

    def clear(self):
        self.set("")
        self.focus_entry()

    def focus_entry(self):
        self.entry.focus_set()

    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        t = self.roles
        self.configure(bg=t["input"], highlightbackground=t["input_border"], highlightcolor=t["focus"])
        self.entry.configure(bg=t["input"], fg=t["text"], insertbackground=t["text"])
        self.hint.configure(bg=t["input"], fg=t["placeholder"])
        self.clear_button.set_theme(t)
        self.clear_button.configure(bg=t["input"])

    _silent = False

    def _changed(self, *_args):
        self._update_hint()
        if self._silent or not callable(self.on_change):
            return
        if self._job is not None:
            self.scope.cancel(self._job)
        self._job = self.scope.after(self.delay_ms, self._fire)

    def _fire(self):
        self._job = None
        self.on_change(self.get())

    def flush(self):
        """Run a pending change callback now (tests, closing a view)."""
        if self._job is not None:
            self.scope.cancel(self._job)
            self._fire()

    def _submit(self, _e=None):
        self.flush()
        if callable(self.on_submit):
            self.on_submit(self.get())
        return "break"

    def _update_hint(self):
        leer = not self.get()
        if leer and self.focus_get() is not self.entry and self.placeholder:
            self.hint.place(in_=self.entry, x=0, rely=0.5, anchor="w")
        else:
            self.hint.place_forget()
        if leer:
            self.clear_button.pack_forget()
        elif not self.clear_button.winfo_ismapped():
            self.clear_button.pack(side="right", padx=2)


class Tooltip:
    """Delayed tooltip for one widget (see module docstring)."""

    def __init__(self, widget, text, roles, delay_ms=500, font=None):
        self.widget, self.text, self.delay_ms = widget, text, int(delay_ms)
        self.roles = color_roles.complete(roles)
        self.font = font
        self.window = None
        self._job = None
        self.scope = window_lifetime.scope_for(widget)
        self._bindings = [(seq, widget.bind(seq, handler, add="+")) for seq, handler in
                          (("<Enter>", self._schedule), ("<Leave>", self.hide), ("<ButtonPress>", self.hide),
                           ("<FocusOut>", self.hide), ("<Destroy>", self.hide))]

    def current_text(self):
        return str(self.text() if callable(self.text) else self.text or "")

    def _schedule(self, _e=None):
        self._cancel()
        self._job = self.scope.after(self.delay_ms, self.show)

    def _cancel(self):
        if self._job is not None:
            self.scope.cancel(self._job)
            self._job = None

    def show(self):
        self._job = None
        text = self.current_text()
        if not text or self.window is not None:
            return None
        try:
            x = self.widget.winfo_rootx() + 8
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
            self.window = tk.Toplevel(self.widget)
            self.window.wm_overrideredirect(True)
            self.window.wm_geometry(f"+{x}+{y}")
            tk.Label(self.window, text=text, justify="left", wraplength=360, font=_font(self.widget, self.font, 9),
                     bg=self.roles["text"], fg=self.roles["card"], padx=8, pady=4).pack()
        except tk.TclError:
            self.window = None
        return self.window

    def hide(self, _e=None):
        self._cancel()
        if self.window is not None:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
            self.window = None

    def detach(self):
        self.hide()
        for sequence, funcid in self._bindings:
            try:
                self.widget.unbind(sequence, funcid)
            except tk.TclError:
                pass
        self._bindings = []


def attach_tooltip(widget, text, roles, delay_ms=500, font=None):
    return Tooltip(widget, text, roles, delay_ms=delay_ms, font=font)


class ToolGroup(tk.Frame):
    def __init__(self, toolbar, name):
        super().__init__(toolbar, bg=toolbar.roles["card"])
        self.toolbar, self.name, self.buttons = toolbar, name, []

    def add_button(self, text, command, **kwargs):
        knopf = ShellButton(self, text, command, self.toolbar.roles, **kwargs)
        knopf.pack(side="left", padx=2, pady=2)
        self.buttons.append(knopf)
        self.toolbar.schedule_layout()
        return knopf


class Toolbar(tk.Frame):
    """Grouped tool buttons with separators; flows onto rows when narrow."""

    def __init__(self, master, roles, wrap=True):
        self.roles = color_roles.complete(roles)
        super().__init__(master, bg=self.roles["card"])
        self.wrap = wrap
        self.groups = []
        self._separators = []
        self.rows = 1
        self.relayouts = 0
        self._pending = None
        self.scope = window_lifetime.scope_for(self)
        # Größenwechsel werden im Leerlauf gebündelt (keine Configure-Kaskade, kein
        # update_idletasks im Ereignis); der Zeitgeberbereich endet mit dem Widget.
        self.bind("<Configure>", lambda _e: self.schedule_layout(), add="+")

    def add_group(self, name):
        gruppe = ToolGroup(self, name)
        self.groups.append(gruppe)
        self.schedule_layout()
        return gruppe

    def schedule_layout(self):
        if self._pending is None and not self.scope.closed:
            self._pending = self.scope.after_idle(self._run_scheduled)

    def _run_scheduled(self):
        self._pending = None
        self._relayout()

    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        self.configure(bg=self.roles["card"])
        for gruppe in self.groups:
            gruppe.configure(bg=self.roles["card"])
            for knopf in gruppe.buttons:
                knopf.set_theme(self.roles)
        for trenner in self._separators:
            trenner.configure(bg=self.roles["line"])

    _layout = None

    def plan(self, available):
        """Row index per group for `available` pixels (pure; used by `_relayout`)."""
        zeilen, zeile, belegt = [], 0, 0
        for index, gruppe in enumerate(self.groups):
            breite = gruppe.winfo_reqwidth() + 9
            if self.wrap and index and belegt + breite > available:
                zeile, belegt = zeile + 1, 0
            zeilen.append(zeile)
            belegt += breite
        return zeilen

    def _relayout(self):
        """Sofortige Neuberechnung (Tests, Host nach Größenwechsel); sicher nach dem Abbau."""
        try:
            if not self.winfo_exists():
                return
            verfuegbar = self.master.winfo_width() if self.master.winfo_width() > 1 else 10 ** 6
        except tk.TclError:
            return
        zeilen = self.plan(verfuegbar)
        if zeilen == self._layout:
            return
        self._layout = zeilen
        self.relayouts += 1
        for trenner in self._separators:
            trenner.destroy()
        self._separators = []
        spalte, vorige = 0, None
        for gruppe, zeile in zip(self.groups, zeilen):
            if zeile != vorige:
                spalte, vorige = 0, zeile
            if spalte:
                trenner = tk.Frame(self, width=1, bg=self.roles["line"])
                trenner.grid(row=zeile, column=spalte, sticky="ns", padx=4, pady=6)
                self._separators.append(trenner)
                spalte += 1
            gruppe.grid(row=zeile, column=spalte, sticky="w")
            spalte += 1
        self.rows = (zeilen[-1] + 1) if zeilen else 1


class SidebarSurface(tk.Frame):
    "Full-height card surface with ordinary Frame geometry for navigation."
    # The non-interactive canvas is placed behind the existing packed children.
    # Insets keep rectangular child surfaces away from the rounded corners.

    def __init__(self, master, *, background, fill, outline, radius=12, width=200, shadow=None, border_width=1, minimum_pad_y=2):
        if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
            raise ValueError("radius must be a non-negative integer")
        self.radius = radius
        self._surface_fill = fill
        self._surface_outline = outline
        self._surface_shadow = shadow
        self.border_width = border_width
        self.minimum_pad_y = max(2, minimum_pad_y)
        super().__init__(master, bg=background, width=width, bd=0,
                         highlightthickness=0, padx=2, pady=max(self.minimum_pad_y, radius) + (2 if shadow else 0), takefocus=0)
        self._surface_canvas = tk.Canvas(self, bg=background, bd=0,
                                         highlightthickness=0, takefocus=0)
        self._surface_canvas.place(x=0, y=0, relwidth=1, relheight=1, bordermode="outside")
        self.tk.call("lower", str(self._surface_canvas))
        self._shadow = self._surface_canvas.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2, state="hidden", outline="", splinesteps=24, tags=("sidebar_shadow",))
        self._surface = self._surface_canvas.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2, smooth=bool(radius), splinesteps=24,
            fill=fill, outline=outline, width=1, tags=("sidebar_surface",))
        self.bind("<Configure>", self._draw_surface, add="+")

    def set_radius(self, radius):
        if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
            raise ValueError("radius must be a non-negative integer")
        if radius != self.radius:
            self.radius = radius
            self.configure(pady=max(self.minimum_pad_y, radius) + (2 if self._surface_shadow else 0))
            self._draw_surface()

    def set_surface(self, background, fill, outline, shadow=None):
        self.configure(bg=background)
        self._surface_canvas.configure(bg=background)
        self._surface_fill, self._surface_outline, self._surface_shadow = fill, outline, shadow
        self.configure(pady=max(self.minimum_pad_y, self.radius) + (2 if shadow else 0))
        self._draw_surface()

    def _draw_surface(self, _event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if min(w, h) <= 3:
            return
        custom_controls.update_card_surface(
            self._surface_canvas, self._surface, self._shadow, w, h, self.radius,
            self._surface_fill, self._surface_outline, self.border_width, self._surface_shadow)


class HeaderCard(tk.Canvas):
    """One rounded surface for a host header and its existing tools row."""

    def __init__(self, master, roles, radius, padding_x, padding_y, *, border_width=1):
        self.roles = color_roles.complete(roles)
        values = (radius, padding_x, padding_y)
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in values):
            raise ValueError("radius and padding values must be non-negative integers")
        self.radius = radius
        self.padding_x = padding_x
        self.padding_y = padding_y
        self.border_width = border_width
        super().__init__(master, width=1, height=1, bg=self.roles["bg"],
                         highlightthickness=0, bd=0, takefocus=0)
        self.body = tk.Frame(self, bg=self.roles["card"], takefocus=0)
        self.identity = tk.Frame(self.body, bg=self.roles["card"], takefocus=0)
        self.compact = tk.Frame(self.body, bg=self.roles["card"], takefocus=0)
        self.tools = tk.Frame(self.body, bg=self.roles["card"], takefocus=0)
        self.identity.pack(fill="x")
        self._body_window = self.create_window(
            self.padding_x + 1, self.padding_y + 1, anchor="nw", window=self.body
        )
        self._shadow = self.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2, state="hidden", outline="", splinesteps=24, tags=("surface_shadow",))
        self._surface = self.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2,
            smooth=True, splinesteps=24, fill=self.roles["card"],
            outline=self.roles["line"], width=1, tags=("surface",),
        )
        # Optional glass depth (host decides via `set_glass`): outer edge below, inner highlight above.
        self.glass = False
        self._glass_edge = self.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2, state="hidden", fill="", splinesteps=24, tags=("surface_glass_edge",))
        self._glass_light = self.create_polygon(
            1, 1, 2, 1, 2, 2, 1, 2, state="hidden", fill="", splinesteps=24, tags=("surface_glass_light",))
        self.tag_lower(self._surface, self._body_window)
        self.tag_lower(self._shadow, self._surface)
        self.tag_lower(self._glass_edge, self._surface)
        self.tag_raise(self._glass_light, self._surface)
        self._layout_scope = window_lifetime.scope_for(self)
        self._layout_job = None
        self.bind("<Configure>", self._on_configure, add="+")
        self.body.bind("<Configure>", self._on_configure, add="+")
        for row in (self.identity, self.compact, self.tools):
            row.bind("<Configure>", self._on_configure, add="+")
            row.bind("<Map>", self._on_configure, add="+")
            row.bind("<Unmap>", self._on_configure, add="+")
        self.schedule_layout()

    def set_theme(self, roles):
        self.roles = color_roles.complete(roles)
        self.configure(bg=self.roles["bg"])
        for widget in (self.body, self.identity, self.compact, self.tools):
            widget.configure(bg=self.roles["card"])
        self._draw()
        self.schedule_layout()

    def set_glass(self, enabled):
        """Show the glass depth edges (roles `glass_shadow` and `glass_highlight`) when the host enables them."""
        enabled = bool(enabled)
        if enabled != self.glass:
            self.glass = enabled
            self._draw()

    def schedule_layout(self):
        if self._layout_job is None:
            self._layout_job = self._layout_scope.after_idle(self._layout)

    def _on_configure(self, _event=None):
        self._draw()
        self.schedule_layout()

    def _layout(self):
        self._layout_job = None
        try:
            if not self.winfo_exists():
                return
            width = self.winfo_width()
            if width <= 1:
                return
            inner_width = max(1, width - 2 * self.padding_x - 2)
            self.coords(self._body_window, self.padding_x + 1, self.padding_y + 1)
            self.itemconfigure(self._body_window, width=inner_width)
            body_height = max(1, self.body.winfo_reqheight())
            # Keine feste Fensterhöhe: Mit height=0 folgt das Canvas-Fenster der
            # Wunschhöhe von body. Wächst ein Slotinhalt, ändert sich body und
            # löst <Configure> und damit ein neues Layout aus. Eine feste Höhe
            # klemmte body und seine Zeilen auf den alten Wert, sodass kein
            # Ereignis mehr kam (Rückmeldung Chess & Chains, 07.12.2026).
            self.itemconfigure(self._body_window, height=0)
            height = body_height + 2 * self.padding_y + 2 + (2 if self.roles.get("card_shadow") else 0)
            if int(self.cget("height")) != height:
                self.configure(height=height)
            self._draw()
        except tk.TclError:
            return

    def _draw(self):
        try:
            width, height = self.winfo_width(), self.winfo_height()
            if width <= 2 or height <= 2:
                return
            custom_controls.update_card_surface(
                self, self._surface, self._shadow, width, height, self.radius,
                self.roles["card"], self.roles["line"], self.border_width, self.roles.get("card_shadow"))
            custom_controls.update_glass_edges(
                self, self._glass_edge, self._glass_light, width, height, self.radius, self.border_width,
                self.roles.get("glass_shadow") if self.glass else None,
                self.roles.get("glass_highlight") if self.glass else None)
        except tk.TclError:
            return
