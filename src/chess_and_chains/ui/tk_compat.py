"""Tk 8.6 / Tk 9 compatibility helpers for ``ttk.Combobox`` selections.

``ttk::combobox current`` reports "no matching value" as ``-1`` in Tk 8.6 but
as an empty string in Tk 9. CPython 3.13+ maps the empty string back to ``-1``
inside ``ttk.Combobox.current()``; CPython 3.11 and 3.12 (both supported by
Chess & Chains) pass it to ``getint`` and raise ``TclError: expected integer
but got ""``. Every combobox read in the product goes through these helpers so
the behavior is the same on every supported Python/Tk pair.

Only the documented empty-string answer is translated. Any other non-integer
answer still raises, so real programming errors stay visible.

SPDX-License-Identifier: MPL-2.0
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from collections.abc import Sequence
from tkinter import ttk

NO_SELECTION = -1


def combobox_index(box: ttk.Combobox) -> int:
    """Return the selected index, or ``NO_SELECTION`` (-1) when nothing matches."""
    answer = box.tk.call(box._w, "current")
    if answer == "":
        return NO_SELECTION
    return box.tk.getint(answer)


def relabel_combobox(box: ttk.Combobox, labels: Sequence[str]) -> None:
    # Preserve the ID order without dispatching a selection event.
    selected = combobox_index(box)
    box.configure(values=labels)
    if 0 <= selected < len(labels):
        box.current(selected)


def combobox_selection(box: ttk.Combobox, count: int) -> int | None:
    """Return the selected index if it addresses one of ``count`` items, else ``None``.

    Guards sequence lookups: a raw ``-1`` would otherwise silently pick the
    last item, and a stale index after a ``values`` change could overrun.
    """
    index = combobox_index(box)
    return index if 0 <= index < count else None
