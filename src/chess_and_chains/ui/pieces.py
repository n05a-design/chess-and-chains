"""Bundled owner artwork, exchangeable renderers and the SVG asset contract."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import tkinter as tk
from bisect import bisect_right
from dataclasses import dataclass
from importlib.resources import as_file, files

from typing import Protocol
from weakref import WeakSet, WeakValueDictionary

from glide_shell.resources import BoundedCache

from ..chess import Color, Piece
from .piece_contract import (
    MAX_SVG_BYTES as MAX_SVG_BYTES,
    PIECE_FILE_NAMES as PIECE_FILE_NAMES,
    SvgContractReport as SvgContractReport,
    validate_svg_piece_set as validate_svg_piece_set,
)
from .theme import INK, PAPER

PIECE_SVG_SIZE = 64
PIECE_FALLBACK_SIZES = (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 80, 96, 112, 128, 160, 192, 256)
_PIECE_COLUMNS = len(PIECE_FILE_NAMES) // 2
_PIECE_CACHE_LIMIT = 48
_ATLAS_CACHE_BYTES = 4 * 1024 * 1024
_ATLAS_CACHE_BANDS = 8


@dataclass(frozen=True, slots=True)
class PieceSetInfo:
    """Descriptor and runtime contract for an available chess piece set."""

    set_id: str                   # "original", "top", "classic"
    asset_version: str            # "V.03", "V.04", "V.05"
    name_de: str                  # "Original", "Draufsicht", "Klassisch"
    name_en: str                  # "Original", "Top view", "Classic"
    subpath: str                  # subdirectory inside piece_assets
    provenance_path: str          # path to provenance documentation
    supports_svg: bool = True
    supports_png_fallback: bool = True
    perspective: str = "front"    # "front" or "top"

    def display_name(self, locale: str = "de") -> str:
        return self.name_de if (locale and locale.startswith("de")) else self.name_en


PIECE_SETS: dict[str, PieceSetInfo] = {
    "original": PieceSetInfo(
        set_id="original",
        asset_version="V.06",
        name_de="Original",
        name_en="Original",
        subpath="original",
        provenance_path="src/chess_and_chains/ui/piece_assets/original/PROVENANCE.md",
        perspective="front",
    ),
    "top": PieceSetInfo(
        set_id="top",
        asset_version="V.04.2",
        name_de="Draufsicht",
        name_en="Top view",
        subpath="top",
        provenance_path="src/chess_and_chains/ui/piece_assets/top/PROVENANCE.md",
        perspective="top",
    ),
    "classic": PieceSetInfo(
        set_id="classic",
        asset_version="V.05.1",
        name_de="Klassisch",
        name_en="Classic",
        subpath="classic",
        provenance_path="src/chess_and_chains/ui/piece_assets/classic/PROVENANCE.md",
        perspective="front",
    ),
}

DEFAULT_PIECE_SET = "original"


def get_piece_set(set_id: str | None) -> PieceSetInfo:
    """Return the registered piece set info or default fallback."""
    if set_id and set_id in PIECE_SETS:
        return PIECE_SETS[set_id]
    if set_id == "front":
        return PIECE_SETS["original"]
    return PIECE_SETS[DEFAULT_PIECE_SET]


def list_piece_sets() -> tuple[PieceSetInfo, ...]:
    """Return all registered piece sets in display order."""
    return tuple(PIECE_SETS.values())


def piece_atlas_box(name: str, band: int) -> tuple[int, int, int, int]:
    """Get the source rectangle for a piece in the two-row atlas band."""
    size = PIECE_FALLBACK_SIZES[band]
    row, column = divmod(PIECE_FILE_NAMES.index(name), _PIECE_COLUMNS)
    left = column * size
    top = row * size
    return left, top, left + size, top + size


def piece_atlas_filename(size: int) -> str:
    """Return the packaged atlas filename for a size in pixels."""
    return f"fallback-{size:03d}.png"


class _FallbackImages:
    """Decoded bands owned by one root, with weak sharing of renderer-owned tiles."""

    def __init__(self, root: tk.Tk) -> None:
        self.atlases = BoundedCache(
            "chess-piece-atlases", _ATLAS_CACHE_BANDS, max_cost=_ATLAS_CACHE_BYTES,
            cost=lambda image: 4 * image.width() * image.height(),
        )
        self.tiles: WeakValueDictionary[tuple[str, str, str, int], tk.PhotoImage] = WeakValueDictionary()

        def release(event: tk.Event) -> None:
            if event.widget is root:
                self.tiles.clear()
                self.atlases.clear()

        root.bind("<Destroy>", release, add="+")

    def discard_unused_bands(self) -> None:
        in_use = {(set_id, version, size) for set_id, version, _name, size in self.tiles}
        self.atlases.invalidate(lambda key: key not in in_use)


class PieceRenderer(Protocol):
    renderer_id: str

    def draw(self, canvas, center_x: float, center_y: float, square_size: float,
             piece: Piece, *, lifted: bool = False) -> None: ...


class OwnerSvgPieces:
    """Scale the supplied SVGs in Tk 9 or use their offline PNG atlas in Tk 8.6."""

    renderer_id = "owner-svg"

    def __init__(self, *, top_view: bool = False, piece_set: str | None = None) -> None:
        if piece_set is not None:
            chosen = piece_set
        elif top_view:
            chosen = "top"
        else:
            chosen = DEFAULT_PIECE_SET
        info = get_piece_set(chosen)
        self.piece_set: str = info.set_id
        self.asset_version: str = info.asset_version
        self.top_view: bool = (info.perspective == "top")
        self._assets = files(__package__).joinpath("piece_assets").joinpath(info.subpath)
        self._svg_sources: dict[str, bytes] = {}
        self._native_svg = tk.TkVersion >= 9
        self._images = BoundedCache("chess-piece-images", _PIECE_CACHE_LIMIT)
        self._fallback_caches: WeakSet[_FallbackImages] = WeakSet()

    def set_piece_set(self, piece_set: str) -> None:
        """Switch the active assets, leaving shared bands available for a later switch back."""
        info = get_piece_set(piece_set)
        if info.set_id == self.piece_set:
            return
        self.piece_set = info.set_id
        self.asset_version = info.asset_version
        self.top_view = (info.perspective == "top")
        self._assets = files(__package__).joinpath("piece_assets").joinpath(info.subpath)
        self._svg_sources.clear()
        self._images.clear()

    def clear_cache(self) -> None:
        """Release this renderer’s references and unowned bands on the Tk thread."""
        self._images.clear()
        for shared in self._fallback_caches:
            shared.discard_unused_bands()
        self._fallback_caches.clear()

    def draw(self, canvas, center_x: float, center_y: float, square_size: float,
             piece: Piece, *, lifted: bool = False) -> tk.PhotoImage:
        size = max(1, round(square_size * (1.08 if lifted else 1)))
        image = self.photo_image(canvas, piece, size)
        canvas.create_image(center_x, center_y, image=image, tags=("piece",))
        return image

    def photo_image(self, master: tk.Misc, piece: Piece, size: int) -> tk.PhotoImage:
        """Return the active owner's artwork using the native SVG or the offline atlas."""
        name = f"{piece.color.value}{piece.kind.value.upper()}.svg"
        return self._load_image(master, name, size)

    def _load_image(self, canvas: tk.Misc, name: str, size: int) -> tk.PhotoImage:
        key = (canvas.tk, self.piece_set, self.asset_version, name)
        if self._native_svg:
            svg_key = (*key, "svg", size)
            cached = self._images.get(svg_key)
            if cached is not None:
                return cached
            source = self._svg_sources.get(name)
            if source is None:
                source = self._svg_sources[name] = self._assets.joinpath(name).read_bytes()
            try:
                image = tk.PhotoImage(master=canvas, data=source,
                                      format=("svg", "-scale", size / PIECE_SVG_SIZE))
            except tk.TclError:
                self._native_svg = False
            else:
                return self._images.put(svg_key, image)

        band = max(0, bisect_right(PIECE_FALLBACK_SIZES, size) - 1)
        tile_size = PIECE_FALLBACK_SIZES[band]
        fallback_key = (*key, "png", tile_size)
        return self._images.get_or_create(fallback_key, lambda: self._copy_png_piece(canvas, name, band))

    def _copy_png_piece(self, canvas: tk.Misc, name: str, band: int) -> tk.PhotoImage:
        root = canvas._root()
        shared = getattr(root, "_chess_piece_fallback", None)
        if shared is None:
            shared = root._chess_piece_fallback = _FallbackImages(root)
        self._fallback_caches.add(shared)
        size = PIECE_FALLBACK_SIZES[band]
        atlas_key = (self.piece_set, self.asset_version, size)
        tile_key = (self.piece_set, self.asset_version, name, size)
        image = shared.tiles.get(tile_key)
        if image is None:
            atlas = shared.atlases.get_or_create(atlas_key, lambda: self._load_atlas(root, size))
            image = tk.PhotoImage(master=root, width=size, height=size)
            root.tk.call(image, "copy", atlas, "-from", *piece_atlas_box(name, band))
            shared.tiles[tile_key] = image
        return image

    def _load_atlas(self, root: tk.Tk, size: int) -> tk.PhotoImage:
        filename = piece_atlas_filename(size)
        try:
            with as_file(self._assets.joinpath(filename)) as path:
                atlas = tk.PhotoImage(master=root, file=str(path), format="png")
            dimensions = (atlas.width(), atlas.height())
            if dimensions != (_PIECE_COLUMNS * size, 2 * size):
                raise tk.TclError(f"unexpected dimensions {dimensions}")
        except (OSError, tk.TclError) as error:
            raise tk.TclError(f"Cannot load piece atlas {self.piece_set}/{filename}: {error}") from error
        return atlas


class GeometricTestPieces:
    """Temporary letter-in-disc pieces; explicitly not product artwork."""

    renderer_id = "geometric-test"

    def draw(self, canvas, center_x: float, center_y: float, square_size: float,
             piece: Piece, *, lifted: bool = False) -> None:
        radius = square_size * (0.31 if not lifted else 0.34)
        white_piece = piece.color is Color.WHITE
        canvas.create_oval(
            center_x - radius, center_y - radius, center_x + radius, center_y + radius,
            fill=PAPER if white_piece else INK,
            outline=INK if white_piece else PAPER,
            width=max(2, int(square_size * 0.035)),
            tags=("piece",),
        )
        canvas.create_text(
            center_x, center_y,
            text=piece.kind.value.upper(),
            fill=INK if white_piece else PAPER,
            font=("TkDefaultFont", -max(8, int(square_size * 0.55)), "bold"),
            tags=("piece",),
        )
