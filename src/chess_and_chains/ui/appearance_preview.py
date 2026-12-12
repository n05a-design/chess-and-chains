"""Preview widgets of the unified settings window (theme colours, pieces).

They only draw; they never touch the running game, the board or the settings
file. Both are driven by the settings draft (``settings_window``) and release
their images and canvas items when they are destroyed.

SPDX-License-Identifier: MPL-2.0
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import tkinter as tk

from ..chess import Color, Piece, PieceType
from .branding import draw_signet_canvas
from .pieces import OwnerSvgPieces, get_piece_set
from .theme import ThemePalette

PREVIEW_PIECES = (
    Piece(Color.WHITE, PieceType.PAWN),
    Piece(Color.BLACK, PieceType.ROOK),
    Piece(Color.WHITE, PieceType.KNIGHT),
    Piece(Color.BLACK, PieceType.BISHOP),
    Piece(Color.WHITE, PieceType.QUEEN),
    Piece(Color.BLACK, PieceType.KING),
)
SQUARE = 32

THEME_CHIP_CAPTION = {
    "de": "Fenster · Fläche · Akzent · Text · Brett hell · Brett dunkel",
    "en": "Window · Surface · Accent · Text · Light square · Dark square",
}


class PiecePreview(tk.Canvas):
    """Six pieces of the chosen set on two board colours."""

    def __init__(self, master: tk.Misc, palette: ThemePalette, piece_set: str, *, background: str) -> None:
        super().__init__(master, width=len(PREVIEW_PIECES) * SQUARE + 2, height=SQUARE + 2,
                         highlightthickness=0, bd=0, background=background)
        self._renderer = OwnerSvgPieces(piece_set=get_piece_set(piece_set).set_id)
        self._squares: list[tuple[int, bool]] = []
        self.draw_count = 0
        self._draw_pieces()
        self.set_palette(palette, background=background)
        self.bind("<Destroy>", self._on_destroy, add="+")

    @property
    def piece_set(self) -> str:
        return self._renderer.piece_set

    def _draw_pieces(self) -> None:
        self.delete("piece")
        for index, piece in enumerate(PREVIEW_PIECES):
            x = index * SQUARE + 1
            if len(self._squares) <= index:
                square = self.create_rectangle(x, 1, x + SQUARE, 1 + SQUARE, width=1)
                self._squares.append((square, index % 2 == 0))
            self._renderer.draw(self, x + SQUARE / 2, 1 + SQUARE / 2, SQUARE - 4, piece)
        self.draw_count += 1

    def set_piece_set(self, piece_set: str) -> None:
        """Redraw only when the set actually changes."""
        set_id = get_piece_set(piece_set).set_id
        if set_id == self._renderer.piece_set:
            return
        self._renderer.set_piece_set(set_id)
        self._draw_pieces()

    def set_palette(self, palette: ThemePalette, *, background: str | None = None) -> None:
        if background is not None:
            self.configure(background=background)
        for square, dark in self._squares:
            self.itemconfigure(square, fill=palette.square_dark if dark else palette.square_light,
                               outline=palette.line)

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self:
            self._renderer.clear_cache()


class ThemePreview(tk.Frame):
    """Signet in the theme colour plus the colour roles of the chosen theme."""

    CHIPS = ("window", "paper", "action_new_bg", "ink", "square_light", "square_dark")

    def __init__(self, master: tk.Misc, palette: ThemePalette, *, background: str, text: str,
                 caption_font: object, language: str = "en") -> None:
        super().__init__(master, background=background)
        self._background = background
        row = tk.Frame(self, background=background)
        row.pack(side="top", anchor="w")
        self.signet = tk.Canvas(row, highlightthickness=0, bd=0, background=background)
        self.signet.pack(side="left", padx=(0, 10))
        self.chips = tk.Canvas(row, width=len(self.CHIPS) * 28 + 2, height=24, highlightthickness=0, bd=0,
                               background=background)
        self.chips.pack(side="left")
        self.caption = tk.Label(self, text=THEME_CHIP_CAPTION.get(language.split("-")[0], THEME_CHIP_CAPTION["en"]),
                                background=background, foreground=text, font=caption_font, anchor="w",
                                justify="left", wraplength=300)
        self.caption.pack(side="top", fill="x", anchor="w", pady=(4, 0))
        self.bind("<Configure>", self._wrap_caption, add="+")
        self.palette = palette
        self.set_palette(palette)

    def _wrap_caption(self, event: tk.Event) -> None:
        if event.widget is self:
            self.caption.configure(wraplength=max(60, event.width - 4))

    def set_palette(self, palette: ThemePalette) -> None:
        self.palette = palette
        draw_signet_canvas(self.signet, 22, palette.view_title, tag="swatch")
        self.chips.delete("chip")
        for index, role in enumerate(self.CHIPS):
            x = index * 28 + 1
            self.chips.create_rectangle(x, 1, x + 26, 23, fill=getattr(palette, role), outline=palette.line,
                                        tags=("chip", f"chip-{role}"))
