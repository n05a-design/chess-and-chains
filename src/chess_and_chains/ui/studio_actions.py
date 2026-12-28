"""Responsive action rows for the Chess studio panels.

SPDX-License-Identifier: MPL-2.0
"""
from tkinter import ttk

from glide_bento.tokens import BentoTokens

from .theme import StyledButton


class StudioActionRows(ttk.Frame):
    """Keep translated action labels and their existing tab order on resize."""

    def __init__(self, master, translate, actions):
        super().__init__(master, style="Glide.Paper.TFrame")
        self._keys = tuple(key for key, _ in actions)
        self.buttons = tuple(
            StyledButton(self, text=translate(key), command=command) for key, command in actions
        )
        self._columns = 0
        self.bind("<Configure>", self._reflow, add="+")
        for button in self.buttons:
            button.bind("<Configure>", self._reflow, add="+")

    def relabel(self, translate):
        for button, key in zip(self.buttons, self._keys, strict=True):
            button.configure(text=translate(key))
        self._reflow()

    def _reflow(self, _event=None):
        gap = BentoTokens().gap_compact
        width = self.winfo_width()
        requests = [button.winfo_reqwidth() for button in self.buttons]
        if sum(requests) + (len(requests) - 1) * gap <= width:
            columns = len(requests)
        else:
            columns = max(1, (width + gap) // (max(requests) + gap))
        if columns == self._columns:
            return
        self._columns = columns
        for index, button in enumerate(self.buttons):
            row, column = divmod(index, columns)
            button.grid(row=row, column=column, sticky="ew",
                        padx=(0, gap if column < columns - 1 else 0),
                        pady=(gap if row else 0, 0))


def fit_studio_label(label, container):
    """Wrap studio descriptions at the visible pane edge."""
    def fit(event):
        if event.width <= 1:
            return

        # Prevent one-pixel geometry oscillation between
        # uniform grid columns while preserving responsive wrapping.
        width = max(1, event.width - 2)
        current = label.winfo_pixels(
            str(label.cget("wraplength"))
        )

        if current > width or width - current > 2:
            label.configure(wraplength=width)

    label.configure(justify="left")
    container.bind("<Configure>", fit, add="+")
