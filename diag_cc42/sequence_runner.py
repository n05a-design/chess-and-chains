"""Run systematic unittest sequence analysis, lifecycle tracing, commit comparison, and delta minimization."""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path


def _signal_name(rc: int) -> str:
    if rc >= 0:
        return "NONE"
    sig = -rc
    try:
        return signal.Signals(sig).name
    except ValueError:
        return f"SIG_{sig}"


def _discover_tests(repo_root: Path) -> list[str]:
    sys.path.insert(0, str(repo_root / "src"))
    sys.path.insert(0, str(repo_root))
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_glide_shell_integration")
    names: list[str] = []

    def walk(s):
        for item in s:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                names.append(item.id())

    walk(suite)
    return names


def _run_tests_subproc(
    repo_root: Path,
    test_ids: list[str],
    *,
    timeout: int = 120,
    instrument: bool = False,
) -> dict[str, object]:
    env = dict(os.environ)
    env["PYTHONFAULTHANDLER"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = f"{repo_root / 'src'}{os.pathsep}{repo_root}"

    runner_code = """
import gc, json, sys, threading, unittest, weakref
import tkinter as tk
from tests import tk_support
from chess_and_chains.ui import app as app_mod

test_ids = json.loads(sys.argv[1])
instrument = sys.argv[2] == "1"

suite = unittest.defaultTestLoader.loadTestsFromNames(test_ids)
if not instrument:
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)

created_roots = []
orig_create_root = tk_support.create_root
def wrapped_create_root(tc):
    r = orig_create_root(tc)
    created_roots.append((tc.id().split(".")[-1], weakref.ref(r)))
    return r
tk_support.create_root = wrapped_create_root

class TraceResult(unittest.TextTestResult):
    def startTest(self, test):
        print(f"[TRACE_START] {test.id().split('.')[-1]} threads={threading.active_count()} tid={threading.get_ident()} gc={gc.get_count()}", flush=True)
        super().startTest(test)
    def stopTest(self, test):
        super().stopTest(test)
        alive = sum(1 for _, ref in created_roots if ref() is not None)
        print(f"[TRACE_STOP] {test.id().split('.')[-1]} alive_roots={alive}/{len(created_roots)} threads={threading.active_count()} gc={gc.get_count()}", flush=True)

res = unittest.TextTestRunner(verbosity=2, resultclass=TraceResult).run(suite)
sys.exit(0 if res.wasSuccessful() else 1)
"""
    t0 = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "faulthandler", "-u", "-c", runner_code, json.dumps(test_ids), "1" if instrument else "0"],
            cwd=str(repo_root),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        rc = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        rc = -9
        stdout = (exc.stdout or b"").decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = (exc.stderr or b"").decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    dt = round(time.monotonic() - t0, 3)
    return {
        "exit_code": rc,
        "signal": _signal_name(rc),
        "timed_out": timed_out,
        "duration_s": dt,
        "stdout": stdout,
        "stderr": stderr,
    }


def _record(
    rows: list[dict[str, object]],
    logs_dir: Path,
    label: str,
    commit: str,
    trial: int,
    test_ids: list[str],
    res: dict[str, object],
) -> dict[str, object]:
    log_name = f"{label}__t{trial}.log"
    (logs_dir / log_name).write_text(
        f"label={label} commit={commit} trial={trial} count={len(test_ids)}\n"
        f"tests={test_ids}\nrc={res['exit_code']} sig={res['signal']} dt={res['duration_s']}s\n"
        f"--- STDOUT ---\n{res['stdout']}\n--- STDERR ---\n{res['stderr']}\n",
        encoding="utf-8",
    )
    row = {
        "label": label,
        "commit": commit,
        "trial": trial,
        "num_tests": len(test_ids),
        "first_test": test_ids[0].split(".")[-1] if test_ids else "",
        "last_test": test_ids[-1].split(".")[-1] if test_ids else "",
        "exit_code": res["exit_code"],
        "signal": res["signal"],
        "timed_out": res["timed_out"],
        "duration_s": res["duration_s"],
        "log_file": log_name,
    }
    rows.append(row)
    print(f"[sequence] {label}@{commit[:8]} t{trial}: rc={row['exit_code']} sig={row['signal']} dt={row['duration_s']}s ({len(test_ids)} tests)", flush=True)
    return row


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(exist_ok=True)
    repo_root = Path(args.repo_root).resolve()

    all_tests = _discover_tests(repo_root)
    (out_dir / "unittest_order.json").write_text(json.dumps(all_tests, indent=2), encoding="utf-8")

    def find_idx(substr: str) -> int:
        for i, t in enumerate(all_tests):
            if substr in t:
                return i
        raise RuntimeError(f"Test not found: {substr}")

    idx18 = find_idx("test_18_")
    idx19 = find_idx("test_19_")
    idx25 = find_idx("test_25_")
    idx26 = find_idx("test_26_")

    rows: list[dict[str, object]] = []
    head_sha = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    sequences: list[tuple[str, list[str], int, bool]] = [
        ("isolated_test_19", [all_tests[idx19]], 3, False),
        ("isolated_test_26", [all_tests[idx26]], 3, False),
        ("pair_test_18_to_19", [all_tests[idx18], all_tests[idx19]], 2, False),
        ("pair_test_25_to_26", [all_tests[idx25], all_tests[idx26]], 2, False),
        ("prefix_01_to_19", all_tests[: idx19 + 1], 3, False),
        ("prefix_01_to_26", all_tests[: idx26 + 1], 3, False),
        ("full_suite_pr_head", all_tests, 3, False),
        ("full_suite_instrumented", all_tests, 1, True),
    ]

    prefix19_crashed = False
    for label, tids, trials, instr in sequences:
        for t in range(1, trials + 1):
            res = _run_tests_subproc(repo_root, tids, instrument=instr)
            row = _record(rows, logs_dir, label, head_sha, t, tids, res)
            if label == "prefix_01_to_19" and row["exit_code"] not in (0, 1):
                prefix19_crashed = True

    # Commit comparison using temporary worktrees
    tmp_base = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
    commits = [
        ("main_e54893cd", "e54893cd715d5a1029dde506055d49aafc696429"),
        ("cc12da37_quit_only", "cc12da37e63f60b4a68f7221acbc13a87d384b3f"),
        ("f9b9187_pre_cc41", "f9b9187158430f7157ecc20b2a85fe6fb1059b8c"),
    ]
    for label, sha in commits:
        wt = tmp_base / f"wt_{sha[:8]}"
        if wt.exists():
            shutil.rmtree(wt, ignore_errors=True)
        add = subprocess.run(["git", "-C", str(repo_root), "worktree", "add", "--detach", str(wt), sha], capture_output=True, text=True)
        if add.returncode != 0:
            print(f"[sequence] worktree {sha} failed: {add.stderr}", flush=True)
            continue
        try:
            wt_tests = _discover_tests(wt)
            for t in (1, 2):
                res = _run_tests_subproc(wt, wt_tests)
                _record(rows, logs_dir, f"commit_{label}", sha, t, wt_tests, res)
        finally:
            subprocess.run(["git", "-C", str(repo_root), "worktree", "remove", "--force", str(wt)], capture_output=True)

    # Automated delta minimization if prefix_01_to_19 crashed
    minimized: list[str] | None = None
    if prefix19_crashed:
        print("[sequence] Starting automated delta minimization on prefix_01_to_19...", flush=True)
        candidate = list(all_tests[: idx19 + 1])
        budget = 20

        def crashes(tids: list[str]) -> bool:
            nonlocal budget
            for attempt in (1, 2):
                if budget <= 0:
                    return False
                budget -= 1
                res = _run_tests_subproc(repo_root, tids)
                _record(rows, logs_dir, f"minimize_len{len(tids)}_b{budget}", head_sha, attempt, tids, res)
                if res["exit_code"] not in (0, 1):
                    return True
            return False

        # Try halving prefix from the front first, then greedy drop
        changed = True
        while changed and len(candidate) > 2 and budget > 1:
            changed = False
            mid = len(candidate) // 2
            second_half = candidate[mid:]
            if crashes(second_half):
                candidate = second_half
                changed = True
                continue
            # Greedy drop from front in chunks of max(1, len//4)
            step = max(1, len(candidate) // 4)
            for start in range(0, len(candidate) - 1, step):
                if budget <= 0:
                    break
                trial_list = candidate[:start] + candidate[start + step :]
                if trial_list and crashes(trial_list):
                    candidate = trial_list
                    changed = True
                    break
        minimized = candidate
        (out_dir / "minimized_sequence.json").write_text(json.dumps(minimized, indent=2), encoding="utf-8")
        print(f"[sequence] Minimized failing subset ({len(minimized)} tests): {[x.split('.')[-1] for x in minimized]}", flush=True)

    csv_path = out_dir / "TEST_SEQUENCE_MATRIX.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    (out_dir / "sequence_results.json").write_text(json.dumps({"rows": rows, "minimized": minimized}, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
