"""Measure D110 cancellation and recovery with a verified local offline bundle.

SPDX-License-Identifier: MPL-2.0
Provide a new scratch directory and CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR.
The scratch profiles remain available for investigating a failed run.

Each cycle executes its ``cancel`` and ``restart`` phases in separate OS child
processes so that each run owns exactly one ``tk.Tk`` root (matching the real
application lifecycle and avoiding Aqua Tk 9.0.3 SIGTRAP crashes when creating
a second root inside the same process).
"""
from __future__ import annotations

import argparse
from contextlib import closing
import csv
import json
import os
from pathlib import Path
import sqlite3
import subprocess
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


def _parse_windows_cim_processes(stdout: str, resolved_lower: str, current_pid: int) -> list[str]:
    """Extract matching Windows process entries from ``ConvertTo-Json`` output."""
    text = stdout.strip()
    if not text:
        return []
    raw = json.loads(text)
    items = raw if isinstance(raw, list) else [raw]
    matches: list[str] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        pid = entry.get("ProcessId")
        if pid == current_pid:
            continue
        exe_path = str(entry.get("ExecutablePath") or "")
        cmdline = str(entry.get("CommandLine") or "")
        if resolved_lower in exe_path.lower() or resolved_lower in cmdline.lower():
            detail = cmdline or exe_path
            matches.append(f"{pid} {detail}".strip())
    return matches


def _parse_tasklist_csv(stdout: str, exe_name_lower: str, current_pid: int) -> list[str]:
    """Extract matching Windows process entries from ``tasklist /FO CSV /NH`` output."""
    matches: list[str] = []
    for row in csv.reader(stdout.splitlines()):
        if len(row) < 2:
            continue
        image_name = row[0].strip()
        pid_text = row[1].strip()
        try:
            pid = int(pid_text)
        except ValueError:
            pid = -1
        if pid == current_pid:
            continue
        if image_name.lower() == exe_name_lower:
            matches.append(f"{pid_text} {image_name}".strip())
    return matches


def lingering_bundle_engines(executable: Path) -> list[str]:
    """Return any running processes referencing the staged Stockfish executable."""
    resolved_path = executable.resolve(strict=False)
    resolved = str(resolved_path)
    current_pid = os.getpid()
    if os.name == "nt":
        resolved_lower = resolved.lower()
        ps_script = (
            "Get-CimInstance Win32_Process | "
            "Select-Object ProcessId,ExecutablePath,CommandLine | "
            "ConvertTo-Json -Compress"
        )
        for shell_exe in ("powershell.exe", "pwsh"):
            try:
                result = subprocess.run(
                    [shell_exe, "-NoProfile", "-Command", ps_script],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
            except OSError:
                continue
            if result.returncode == 0:
                try:
                    return _parse_windows_cim_processes(result.stdout, resolved_lower, current_pid)
                except json.JSONDecodeError:
                    pass
        try:
            tasklist = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except OSError as error:
            raise RuntimeError(
                f"Could not inspect running Windows processes for Stockfish cleanup: {error}"
            ) from error
        if tasklist.returncode != 0:
            raise RuntimeError(
                f"Could not inspect running Windows processes for Stockfish cleanup "
                f"(tasklist exit {tasklist.returncode})"
            )
        return _parse_tasklist_csv(tasklist.stdout, resolved_path.name.lower(), current_pid)

    result = subprocess.run(
        ["ps", "-axo", "pid,command"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ps process check failed (exit {result.returncode})")
    matches: list[str] = []
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split(None, 1)
        try:
            pid = int(parts[0])
        except ValueError:
            pid = -1
        if pid == current_pid:
            continue
        if resolved in stripped:
            matches.append(stripped)
    return matches


def pump_until(app: ChessApp, ready: Callable[[ChessApp], bool], *, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not ready(app) and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.01)
    if not ready(app):
        raise RuntimeError(f"Condition not reached, remaining workers: {worker_names()}")


def close_and_check(app: ChessApp, layout: DataLayout) -> tuple[float, list[str], str]:
    start = time.monotonic()
    app.close()
    pump_until(app, lambda current: current._resources_released, timeout=15)
    remaining = worker_names()
    with closing(sqlite3.connect(layout.database)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
    close_ms = round((time.monotonic() - start) * 1000, 2)
    if remaining or integrity != "ok":
        raise RuntimeError(
            f"shutdown integrity check failed: remaining={remaining}, integrity={integrity}"
        )
    return close_ms, remaining, integrity


def _run_worker(phase: str, data_dir: Path, run_index: int) -> int:
    bundle = discover_bundle().bundle
    if bundle is None or bundle.engine is None or bundle.puzzle_pack is None:
        raise RuntimeError("a real Stockfish 19 / NNUE / lichess-core-20k bundle is required")
    executable = bundle.engine.executable.absolute()
    original_sha = provisioning.file_sha256
    layout = DataLayout(data_dir)
    errors: list[str] = []

    def unraisable(details) -> None:
        errors.append(
            f"{threading.current_thread().name}: "
            f"{getattr(details.object, '__qualname__', type(details.object).__name__)}: "
            f"{details.exc_value}"
        )

    def tk_error(error_type, error, _traceback) -> None:
        errors.append(f"{error_type.__name__}: {error}")

    with patch.object(sys, "unraisablehook", unraisable):
        if phase == "cancel":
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
                active = worker_names()
                tk_ver = str(app.root.tk.call("package", "provide", "Tk"))
                close_ms, remaining, integrity = close_and_check(app, layout)
                if not cancellation_seen.is_set():
                    raise RuntimeError("Provisioning did not observe the cancellation signal")
            payload = {
                "run": run_index,
                "phase": "cancel",
                "tk": tk_ver,
                "active": active,
                "close_ms": close_ms,
                "remaining": remaining,
                "integrity": integrity,
                "cancelled": cancellation_seen.is_set(),
            }
        elif phase == "restart":
            app = launch(mainloop=False, data_layout=layout)
            app.root.report_callback_exception = tk_error
            pump_until(
                app,
                lambda current: bool(current.offline_problems)
                or (
                    current.pack.manifest.pack_id == bundle.puzzle_pack.pack_id
                    and current.settings.engine_profile_id is not None
                ),
                timeout=90,
            )
            if app.offline_problems or len(app.pack.puzzles) != bundle.puzzle_pack.count:
                raise RuntimeError(f"Offline recovery failed: {app.offline_problems}")
            puzzles = len(app.pack.puzzles)
            close_ms, remaining, integrity = close_and_check(app, layout)
            payload = {
                "run": run_index,
                "phase": "restart",
                "puzzles": puzzles,
                "close_ms": close_ms,
                "remaining": remaining,
                "integrity": integrity,
            }
        else:
            raise ValueError(f"Unknown worker phase: {phase}")

    if errors:
        raise RuntimeError(f"Tk callback or destructor errors: {errors}")
    print(json.dumps(payload), flush=True)
    return 0


def _invoke_phase(phase: str, data_dir: Path, run_index: int) -> dict:
    command = [
        sys.executable,
        "-B",
        str(Path(__file__).resolve()),
        "--worker-phase",
        phase,
        "--worker-data-dir",
        str(data_dir),
        "--worker-run-index",
        str(run_index),
        str(data_dir.parent),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=150, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"run {run_index} phase {phase} failed (exit {result.returncode}):\n"
            f"stdout: {result.stdout.strip()}\nstderr: {result.stderr.strip()}"
        )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--worker-phase", choices=("cancel", "restart"), help=argparse.SUPPRESS)
    parser.add_argument("--worker-data-dir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--worker-run-index", type=int, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker_phase is not None:
        if args.worker_data_dir is None:
            parser.error("--worker-data-dir is required with --worker-phase")
        return _run_worker(args.worker_phase, args.worker_data_dir, args.worker_run_index)

    if not 1 <= args.runs <= 10:
        parser.error("runs must be between 1 and 10")
    bundle = discover_bundle().bundle
    if (
        bundle is None
        or bundle.engine is None
        or bundle.engine.version != "19"
        or bundle.engine.nnue is None
        or bundle.puzzle_pack is None
        or bundle.puzzle_pack.pack_id != "lichess-core-20k"
        or bundle.puzzle_pack.count != 20000
    ):
        parser.error("a real Stockfish 19 / NNUE / lichess-core-20k bundle is required")
    problems = verify_bundle(bundle, deep=True)
    if problems:
        parser.error("; ".join(problems))

    args.output.mkdir(parents=True, exist_ok=False)
    for index in range(1, args.runs + 1):
        data_dir = args.output / str(index) / "data"
        cancelled = _invoke_phase("cancel", data_dir, index)
        print(
            index,
            "active during Stockfish SHA-256",
            cancelled["active"],
            "Tk",
            cancelled["tk"],
            flush=True,
        )
        print(
            f"{index} cancelled",
            "close_ms",
            cancelled["close_ms"],
            "remaining",
            cancelled["remaining"],
            "integrity",
            cancelled["integrity"],
            flush=True,
        )
        leftover = lingering_bundle_engines(bundle.engine.executable)
        if leftover:
            raise RuntimeError(f"{index} cancelled: lingering Stockfish processes: {leftover}")

        restarted = _invoke_phase("restart", data_dir, index)
        print(
            f"{index} restart",
            "close_ms",
            restarted["close_ms"],
            "remaining",
            restarted["remaining"],
            "integrity",
            restarted["integrity"],
            flush=True,
        )
        leftover = lingering_bundle_engines(bundle.engine.executable)
        if leftover:
            raise RuntimeError(f"{index} restart: lingering Stockfish processes: {leftover}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
