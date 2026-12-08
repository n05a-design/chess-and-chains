"""Manual native source probe; requires a verified staged offline bundle.

SPDX-License-Identifier: MPL-2.0
Use an explicit fresh scratch folder and CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR.
Profiles are deliberately retained for investigation if a worker remains alive.
"""
from pathlib import Path
import argparse
from contextlib import closing
import sqlite3
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.resources.bundled import discover_bundle  # noqa: E402
from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import launch  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.runs <= 10:
        parser.error("runs must be between 1 and 10")
    bundle = discover_bundle().bundle
    if bundle is None or bundle.puzzle_pack is None or bundle.puzzle_pack.count != 20000:
        parser.error("a real 20,000-puzzle offline bundle is required")
    args.output.mkdir(parents=True, exist_ok=False)
    for i in range(args.runs):
        layout = DataLayout(args.output / str(i + 1) / "data")
        app = launch(mainloop=False, data_layout=layout)
        until = time.monotonic() + 2
        while time.monotonic() < until:
            app.root.update()
            time.sleep(0.02)
        active = [t.name for t in threading.enumerate() if t.name.startswith("glide-shell-task")]
        start = time.monotonic()
        app.request_shutdown()
        app.close()
        remaining = [t.name for t in threading.enumerate() if t.name.startswith("glide-shell-task")]
        with closing(sqlite3.connect(layout.database)) as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        print(i + 1, "before", active, "close_ms", round((time.monotonic() - start) * 1000, 2),
              "remaining", remaining, "integrity", integrity, flush=True)
        if not active or remaining or integrity != "ok":
            return 1
        app = launch(mainloop=False, data_layout=layout)
        app.request_shutdown()
        app.close()
        if any(t.name.startswith("glide-shell-task") for t in threading.enumerate()):
            return 1
        print("restart and close ok", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
