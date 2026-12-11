"""Wheel and trackpad routing for scrollable areas (one router per window).

SPDX-License-Identifier: MPL-2.0

Why: views bound the wheel to each child widget once, while building. Widgets
created later (refreshed Bento cards, new rows, translated buttons) never got
the binding, so the wheel did nothing over most texts, buttons and cards. Tk 9
on macOS also reports trackpad scrolling as ``<TouchpadScroll>``, which no view
handled at all.

How: every widget carries its toplevel in its bindtags. The router binds the
wheel events once on the toplevel tag, so it sees the event for *every*
descendant, including widgets created later, and needs no ``bind_all``. From
the widget under the pointer it walks up to the nearest registered area and
scrolls exactly that one. A natively scrollable child (Text, Listbox,
Treeview) or a widget with its own wheel binding (chart zoom, board) keeps the
event; it is never forwarded to a second container in the same turn.

Lifecycle: the bindings live as long as the toplevel; ``close()`` removes them
early, areas unregister themselves on ``<Destroy>``.

The Tk-free helpers (``wheel_units``, ``touchpad_vertical``, ``WheelAccumulator``)
carry the platform rules and are unit tested.
"""
from __future__ import annotations

import tkinter as tk
from typing import Callable

WHEEL_SEQUENCES = ("<MouseWheel>", "<Button-4>", "<Button-5>", "<TouchpadScroll>")
NATIVE_SCROLL_CLASSES = frozenset({"Text", "Listbox", "Treeview"})
TOUCHPAD_PIXELS_PER_UNIT = 20
_SHIFT = 0x0001


def wheel_units(num: int | None, delta: int, windowing: str, tk_major: int) -> float:
    """Signed scroll units (positive = down) for one ``<MouseWheel>``/``<Button-4/5>`` event.

    X11 Tk 8.6 sends Button-4/5 per notch. Windows and every Tk 9 platform send
    multiples of 120 per notch (fractions for precise wheels). Aqua Tk 8.6 sends
    whole lines, often ±1 per trackpad step.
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


def touchpad_vertical(delta: int) -> int:
    """Vertical pixel component of a Tk 9 ``<TouchpadScroll>`` delta (signed low 16 bits)."""
    vertical = int(delta) & 0xFFFF
    if vertical >= 0x8000:
        vertical -= 0x10000
    return vertical


class WheelAccumulator:
    """Collects fractional units so slow trackpad motion still scrolls."""

    def __init__(self) -> None:
        self.rest = 0.0

    def take(self, units: float) -> int:
        if units and self.rest and (units > 0) != (self.rest > 0):
            self.rest = 0.0  # direction change: drop the old remainder
        self.rest += units
        whole = int(self.rest)
        self.rest -= whole
        return whole


class ScrollRouter:
    """Route wheel events of one toplevel to the nearest registered area."""

    def __init__(self, toplevel: tk.Misc) -> None:
        self.toplevel = toplevel
        self._areas: dict[str, Callable[[int], bool]] = {}
        self._accumulators: dict[str, WheelAccumulator] = {}
        self.windowing = str(toplevel.tk.call("tk", "windowingsystem"))
        try:
            self.tk_major = int(str(toplevel.tk.call("info", "patchlevel")).split(".")[0])
        except (tk.TclError, ValueError):
            self.tk_major = 8
        self._bindings: list[tuple[str, str]] = []
        for sequence in WHEEL_SEQUENCES:
            try:
                handler = self._on_touchpad if sequence == "<TouchpadScroll>" else self._on_wheel
                funcid = toplevel.bind(sequence, handler, add="+")
            except tk.TclError:  # <TouchpadScroll> is unknown before Tk 9
                continue
            self._bindings.append((sequence, funcid))
        self._destroy_id = toplevel.bind("<Destroy>", self._on_toplevel_destroy, add="+")
        self.closed = False

    # --- registration ---------------------------------------------------------
    @classmethod
    def for_widget(cls, widget: tk.Misc) -> "ScrollRouter":
        toplevel = widget.winfo_toplevel()
        router = getattr(toplevel, "_glide_scroll_router", None)
        if router is None or router.closed:
            router = cls(toplevel)
            toplevel._glide_scroll_router = router  # type: ignore[attr-defined]
        return router

    def register(self, area: tk.Misc, scroll: Callable[[int], bool] | None = None,
                 target: tk.Misc | None = None) -> None:
        """Let wheel turns over ``area`` (and every later descendant) scroll it.

        ``scroll(units)`` returns whether anything moved; by default ``target``
        (or ``area``) is scrolled with ``yview_scroll``.
        """
        key = str(area)
        self._areas[key] = scroll or _yview_scroller(target if target is not None else area)
        self._accumulators[key] = WheelAccumulator()
        area.bind("<Destroy>", lambda event, k=key: self._forget(event, k), add="+")

    def unregister(self, area: tk.Misc) -> None:
        self._areas.pop(str(area), None)
        self._accumulators.pop(str(area), None)

    def _forget(self, event: tk.Event, key: str) -> None:
        if str(event.widget) == key:
            self._areas.pop(key, None)
            self._accumulators.pop(key, None)

    def close(self) -> None:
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
        self._bindings.clear()
        self._areas.clear()
        self._accumulators.clear()
        if getattr(self.toplevel, "_glide_scroll_router", None) is self:
            self.toplevel._glide_scroll_router = None  # type: ignore[attr-defined]

    def _on_toplevel_destroy(self, event: tk.Event) -> None:
        if event.widget is self.toplevel:
            self.close()

    # --- routing --------------------------------------------------------------
    def _on_touchpad(self, event: tk.Event) -> str | None:
        pixels = touchpad_vertical(_int(getattr(event, "delta", 0)))
        return self._route(event, -pixels / TOUCHPAD_PIXELS_PER_UNIT)

    def _on_wheel(self, event: tk.Event) -> str | None:
        if _int(getattr(event, "state", 0)) & _SHIFT:
            return None  # horizontal intent; vertical areas ignore it
        num = getattr(event, "num", None)
        num = num if num in (4, 5) else None
        delta = 0 if num else _int(getattr(event, "delta", 0))
        return self._route(event, wheel_units(num, delta, self.windowing, self.tk_major))

    def _route(self, event: tk.Event, units: float) -> str | None:
        widget = event.widget
        if isinstance(widget, str):
            try:
                widget = self.toplevel.nametowidget(widget)
            except (KeyError, tk.TclError):
                return None
        if not units:
            return None
        direction = 1 if units > 0 else -1
        current: tk.Misc | None = widget
        first = True
        while current is not None:
            key = str(current)
            scroll = self._areas.get(key)
            if scroll is not None:
                steps = self._accumulators[key].take(units)
                if steps:
                    scroll(steps)
                return "break"
            if first and _has_own_wheel_binding(current):
                return None  # e.g. chart zoom: the widget handled it itself
            if current.winfo_class() in NATIVE_SCROLL_CLASSES and _can_scroll(current, direction):
                return "break"  # its class binding scrolled it; do not move a second area
            if current is self.toplevel:
                break
            current = current.master
            first = False
        return None


def _int(value: object) -> int:
    try:
        return int(value)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return 0


def _yview_scroller(widget: tk.Misc) -> Callable[[int], bool]:
    def scroll(steps: int) -> bool:
        before = widget.yview()
        widget.yview_scroll(steps, "units")
        return widget.yview() != before
    return scroll


def _can_scroll(widget: tk.Misc, direction: int) -> bool:
    try:
        first, last = widget.yview()
    except (tk.TclError, AttributeError, ValueError):
        return False
    return first > 0.0 if direction < 0 else last < 1.0


def _has_own_wheel_binding(widget: tk.Misc) -> bool:
    try:
        return any(widget.bind(sequence) for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"))
    except tk.TclError:
        return False
