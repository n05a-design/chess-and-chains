"""Measure D110 cancellation and recovery with a verified local offline bundle.

SPDX-License-Identifier: MPL-2.0
Provide a new scratch directory and CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR.
The scratch profiles remain available for investigating a failed run.
"""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import threading
import time
from typing import Callable
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.resources import provisioning  # noqa: E402
from chess_and_chains.resources.bundled import discover_bundle, verify_bundle  # noqa: E402
from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import ChessApp, launch  # noqa: E402


def worker_names() -> list[str]:
    return [t.name for t in threading.enumerate() if t.name.startswith("glide-shell-task-")]


def pump_until(app: ChessApp, ready: Callable[[ChessApp], bool], *, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not ready(app) and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.01)
    if not ready(app):
        raise RuntimeError(f"Condition not reached, remaining workers: {worker_names()}")


def close_and_check(app: ChessApp, layout: DataLayout, label: str) -> None:
    start = time.monotonic()
    app.close()
    pump_until(app, lambda current: current._resources_released, timeout=15)
    remaining = worker_names()
    with closing(sqlite3.connect(layout.database)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
    print(label, "close_ms", round((time.monotonic() - start) * 1000, 2),
          "remaining", remaining, "integrity", integrity, flush=True)
    if remaining or integrity != "ok":
        raise RuntimeError(f"{label}: shutdown integrity check failed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.runs <= 10:
        parser.error("runs must be between 1 and 10")
    bundle = discover_bundle().bundle
    if (bundle is None or bundle.engine is None or bundle.engine.version != "19" or
            bundle.engine.nnue is None or bundle.puzzle_pack is None or
            bundle.puzzle_pack.pack_id != "lichess-core-20k" or bundle.puzzle_pack.count != 20000):
        parser.error("a real Stockfish 19 / NNUE / lichess-core-20k bundle is required")
    problems = verify_bundle(bundle, deep=True)
    if problems:
        parser.error("; ".join(problems))

    args.output.mkdir(parents=True, exist_ok=False)
    executable = bundle.engine.executable.absolute()
    original_sha = provisioning.file_sha256
    errors = []

    def unraisable(details):
        errors.append(f"{threading.current_thread().name}: "
                      f"{getattr(details.object, '__qualname__', type(details.object).__name__)}: "
                      f"{details.exc_value}")

    def tk_error(error_type, error, _traceback):
        errors.append(f"{error_type.__name__}: {error}")

    with patch.object(sys, "unraisablehook", unraisable):
        for index in range(1, args.runs + 1):
            layout = DataLayout(args.output / str(index) / "data")
            hashing = threading.Event()
            cancellation_seen = threading.Event()

            def observed_sha(path, *, cancel_event=None):
                if path == executable and cancel_event is not None:
                    hashing.set()
                    if not cancel_event.wait(15):
                        raise RuntimeError("The host did not signal provisioning cancellation")
                    cancellation_seen.set()
                return original_sha(path, cancel_event=cancel_event)

            with patch.object(provisioning, "file_sha256", observed_sha):
                app = launch(mainloop=False, data_layout=layout)
                app.root.report_callback_exception = tk_error
                pump_until(app, lambda _: hashing.is_set(), timeout=15)
                print(index, "active during Stockfish SHA-256", worker_names(),
                      "Tk", app.root.tk.call("package", "provide", "Tk"), flush=True)
                close_and_check(app, layout, f"{index} cancelled")
                if not cancellation_seen.is_set():
                    raise RuntimeError("Provisioning did not observe the cancellation signal")
            del app

            app = launch(mainloop=False, data_layout=layout)
            app.root.report_callback_exception = tk_error
            pump_until(app, lambda current: bool(current.offline_problems) or (
                current.pack.manifest.pack_id == bundle.puzzle_pack.pack_id and
                current.settings.engine_profile_id is not None
            ), timeout=90)
            if app.offline_problems or len(app.pack.puzzles) != bundle.puzzle_pack.count:
                raise RuntimeError(f"Offline recovery failed: {app.offline_problems}")
            close_and_check(app, layout, f"{index} restart")
            del app
            if errors:
                raise RuntimeError(f"Tk callback or destructor errors: {errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
