"""Wheel and trackpad routing for scrollable areas (one router per window).

SPDX-License-Identifier: MPL-2.0

Since the Glide Shell 0.17.0 checkpoint (`240d2b60`) the router is the shared
`glide_shell.workspaces.ScrollRouter` (Shell 0.15.0, D113), which was ported
from this module. Chess & Chains no longer keeps a second implementation:
two routers on the same toplevel would compete for the same wheel events
(G4/G6 matrix row 5, "exactly one router per window"). This module stays as
the stable host import path for `app.py`, `glide_views.py` and the tests.

Behaviour is unchanged: the router binds the wheel once on the toplevel tag,
walks from the widget under the pointer to the nearest registered area, leaves
the event to natively scrollable children (Text, Listbox, Treeview) and to
widgets with their own wheel binding (board, chart zoom), and handles Tk 9
``<TouchpadScroll>``.
"""
from __future__ import annotations

from glide_shell.workspaces import (
    NATIVE_SCROLL_CLASSES,
    TOUCHPAD_PIXELS_PER_UNIT,
    WHEEL_SEQUENCES,
    ScrollRouter,
    WheelAccumulator,
    touchpad_vertical,
    wheel_units,
)

__all__ = [
    "NATIVE_SCROLL_CLASSES",
    "TOUCHPAD_PIXELS_PER_UNIT",
    "WHEEL_SEQUENCES",
    "ScrollRouter",
    "WheelAccumulator",
    "touchpad_vertical",
    "wheel_units",
]
