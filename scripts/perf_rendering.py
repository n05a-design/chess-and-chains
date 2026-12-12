#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Measure rendering in fresh Tk processes on either side of an E4 change."""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from perf_phases import ROOT, _ms, _peak_rss_mb, _summary

SETS = ("original", "top", "classic")


def measure(set_id: str, force_png: bool, startup: bool) -> dict:
    import tkinter as tk
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    from chess_and_chains.chess import ChessGame, Color, Piece, PieceType
    from chess_and_chains.chess.material import CapturedGroup, PlayerMaterial
    from chess_and_chains.ui.appearance_preview import PiecePreview
    from chess_and_chains.ui.board import BoardCanvas
    from chess_and_chains.ui.captured_material import CapturedMaterialBar
    from chess_and_chains.ui.pieces import OwnerSvgPieces
    from chess_and_chains.ui.theme import LIGHT_THEME

    class ProbeRenderer(OwnerSvgPieces):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            if force_png:
                self._native_svg = False

    png_loads = []
    original_photo = tk.PhotoImage

    def timed_photo(*args, **kwargs):
        path = kwargs.get("file")
        if kwargs.get("format") != "png" or not path:
            return original_photo(*args, **kwargs)
        start = time.perf_counter()
        image = original_photo(*args, **kwargs)
        png_loads.append({"file": Path(path).name, "width": image.width(),
                          "height": image.height(), "ms": _ms(start)})
        return image

    if startup:
        from chess_and_chains.storage import DataLayout
        from chess_and_chains.ui.app import ChessApp, launch
        from glide_shell.app_host import AppHost
        phases = []
        window_times = {}
        create_root = AppHost.create_root
        initialize = ChessApp.__init__
        redraw = BoardCanvas.redraw

        def timed_redraw(board):
            start = time.perf_counter()
            redraw(board)
            phases.append(_ms(start))

        def timed_root(host):
            root = create_root(host)

            def mapped(event):
                if event.widget is root:
                    window_times.setdefault("first_map_ms", _ms(start))

            root.bind("<Map>", mapped, add="+")
            if root.winfo_viewable():
                window_times.setdefault("first_map_ms", _ms(start))
            return root

        def timed_init(app, root, *args, **kwargs):
            initialize(app, root, *args, **kwargs)
            window_times["app_built_ms"] = _ms(start)

            def ready():
                if root.winfo_viewable():
                    window_times.setdefault("mapped_idle_ms", _ms(start))

            root.after_idle(ready)

        with TemporaryDirectory(prefix="cc-e4-startup-") as profile:
            start = float(os.environ["CC_E4_START"])
            with (patch.object(AppHost, "create_root", timed_root),
                  patch.object(ChessApp, "__init__", timed_init),
                  patch.object(BoardCanvas, "redraw", timed_redraw)):
                app = launch(mainloop=False, data_layout=DataLayout(Path(profile)))
                app.root.update()
                if app.root.winfo_viewable():
                    window_times.setdefault("mapped_idle_ms", _ms(start))
            result = {**window_times, "update_done_ms": _ms(start), "mapped": bool(app.root.winfo_viewable()),
                      "board_redraws": len(phases), "board_redraw_total_ms": round(sum(phases), 2),
                      "board_redraw_ms": phases,
                      "tk": app.root.tk.call("package", "provide", "Tk")}
            app.close()
            while not app._resources_released:
                app.root.update()
                time.sleep(0.005)
            if "mapped_idle_ms" not in result or not result["mapped"]:
                raise RuntimeError("The launch did not map the main window")
            return result

    root = tk.Tk()
    root.geometry("660x650")
    renderer = ProbeRenderer(piece_set=set_id)
    board = BoardCanvas(root, lambda _move: None, renderer=renderer)
    board.pack(fill="both", expand=True)
    root.update()
    record = {"tk": root.tk.call("package", "provide", "Tk"),
              "window_system": root.tk.call("tk", "windowingsystem"), "png_loads": png_loads}

    def phase(name, action):
        lateness = []
        due = time.perf_counter() + 0.001
        alarm = root.after(1, lambda: lateness.append(max(0.0, _ms(due))))
        start = time.perf_counter()
        previous_loads = len(png_loads)
        action()
        root.update_idletasks()
        record[f"{name}_ms"] = _ms(start)
        root.update()
        if not lateness:
            root.after_cancel(alarm)
        record[f"{name}_event_late_ms"] = lateness[0] if lateness else 0
        record[f"{name}_png_decodes"] = len(png_loads) - previous_loads

    try:
        with patch("chess_and_chains.ui.pieces.tk.PhotoImage", timed_photo):
            phase("board_first", lambda: board.set_position(ChessGame().state, (), None, False))
            record["first_band_decode_ms"] = png_loads[0]["ms"] if png_loads else None
            phase("board_repeat", board.redraw)
            record["first_square_px"] = board._square_size
            phase("resize", lambda: root.geometry("800x800"))
            record["resized_square_px"] = board._square_size
            if record["first_square_px"] == record["resized_square_px"]:
                raise RuntimeError("The probe did not change board size")
            phase("resize_back", lambda: root.geometry("660x650"))
            with patch("chess_and_chains.ui.appearance_preview.OwnerSvgPieces", ProbeRenderer):
                def show_preview():
                    preview = PiecePreview(root, LIGHT_THEME, set_id, background=LIGHT_THEME.acetate)
                    preview.pack()
                    root.update_idletasks()
                    preview.destroy()

                phase("appearance_preview", show_preview)
            bar = CapturedMaterialBar(root, Color.WHITE, lambda key, **_kw: key,
                                      piece_renderer=ProbeRenderer(piece_set=set_id))
            bar.pack()
            root.update()
            captured = Piece(Color.BLACK, PieceType.QUEEN)
            material = PlayerMaterial(Color.WHITE, (captured,), (CapturedGroup(captured, 1),), 9, 9)
            phase("material", lambda: bar.set_material(Color.WHITE, material))
            phase("material_repeat", lambda: bar.set_material(Color.WHITE, material))
            phase("switch", lambda: board.set_piece_set(SETS[(SETS.index(set_id) + 1) % len(SETS)]))
            phase("switch_back", lambda: board.set_piece_set(set_id))
        record["render_path"] = "svg" if renderer._native_svg else "png"
        record["renderer_cache"] = renderer._images.stats()
        record["active_tk_images"] = len(root.image_names())
        shared = getattr(root, "_chess_piece_fallback", None)
        if shared is not None:
            record["atlas_cache"] = shared.atlases.stats()
        record["rss_peak_mb"] = _peak_rss_mb()
        return record
    finally:
        root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--force-png", action="store_true")
    parser.add_argument("--startup", action="store_true")
    parser.add_argument("--child", choices=SETS, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.child:
        print(json.dumps(measure(options.child, options.force_png, options.startup)))
        return
    if options.out is None:
        parser.error("--out is required")
    source = options.source.resolve()
    series = {}
    for set_id in (("original",) if options.startup else SETS):
        samples = []
        for _ in range(options.runs):
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--child", set_id]
            if options.force_png:
                command.append("--force-png")
            if options.startup:
                command.append("--startup")
            env = dict(os.environ, PYTHONPATH=str(source / "src"), CC_E4_START=str(time.perf_counter()))
            output = subprocess.check_output(command, cwd=source, env=env, text=True, timeout=60)
            samples.append(json.loads(output.splitlines()[-1]))
        series[set_id] = {"samples": samples, "summary": _summary(samples)}
    options.out.write_text(json.dumps({
        "source": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip(),
        "platform": platform.platform(), "python": sys.version.split()[0],
        "force_png": options.force_png, "startup": options.startup, "series": series,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
