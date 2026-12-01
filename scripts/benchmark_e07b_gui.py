# SPDX-License-Identifier: MPL-2.0
"""Measure the same synthetic play and resize path in two Chess & Chains source trees."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import tempfile
from time import perf_counter_ns

from chess_and_chains import __version__
from chess_and_chains.chess import Move
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import launch


def measure(cases):
    actions = ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6")
    samples = {key: [] for key in ("launch_ms", "board_open_ms", "play_ms", "resize_ms", "close_ms")}
    digests = set()
    for _ in range(cases):
        with tempfile.TemporaryDirectory(prefix="chess-e07b-bench-") as directory:
            started = perf_counter_ns()
            app = launch(mainloop=False, data_layout=DataLayout(Path(directory)))
            try:
                app.root.update()
                mapped = perf_counter_ns()
                if hasattr(app, "show_board"):
                    app.show_board()
                app.root.update()
                board = perf_counter_ns()
                for action in actions:
                    app._play_move(Move.from_uci(action))
                    app.root.update_idletasks()
                played = perf_counter_ns()
                for width, height in ((860, 700), (1280, 800), (1000, 740), (1180, 820)):
                    app.root.geometry(f"{width}x{height}")
                    app.root.update()
                resized = perf_counter_ns()
                digests.add(hashlib.sha256(app._current_pgn().encode("utf-8")).hexdigest())
                tk_version = app.root.tk.call("info", "patchlevel")
            finally:
                app.close()
            stamps = (started, mapped, board, played, resized, perf_counter_ns())
            for key, start, end in zip(samples, stamps, stamps[1:]):
                samples[key].append(round((end - start) / 1e6, 3))
    return {"app": __version__, "platform": platform.platform(), "python": platform.python_version(),
            "tk": tk_version, "cases": cases, "moves": actions, "pgn_sha256": sorted(digests),
            "metrics": {key: {"median_ms": round(statistics.median(values), 3),
                              "max_ms": max(values), "samples_ms": values}
                        for key, values in samples.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", type=int, default=8)
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("--cases must be positive")
    args.out.write_text(json.dumps(measure(args.cases), indent=2) + "\n", encoding="utf-8")
