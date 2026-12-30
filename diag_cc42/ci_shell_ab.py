"""Reproduce and A/B-isolate `scripts/ci_tests.py gui --group shell` on macOS Aqua."""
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
from pathlib import Path


def _signal_name(rc: int) -> str:
    if rc >= 0:
        return "NONE"
    sig = -rc
    try:
        return signal.Signals(sig).name
    except ValueError:
        return f"SIG_{sig}"


def _snapshot_ips() -> set[Path]:
    found: set[Path] = set()
    for base in (Path.home() / "Library" / "Logs" / "DiagnosticReports", Path("/Library/Logs/DiagnosticReports")):
        if base.is_dir():
            for p in base.iterdir():
                if p.suffix in (".ips", ".crash"):
                    found.add(p)
    return found


def _parse_ips_files(ips_dir: Path, summary_path: Path) -> None:
    lines_out: list[str] = []
    for p in sorted(ips_dir.glob("*.ips")):
        lines_out.append(f"=== {p.name} ===")
        raw = p.read_text(encoding="utf-8", errors="replace")
        raw_lines = raw.splitlines()
        payload = None
        for candidate in ("\n".join(raw_lines[1:]), raw):
            try:
                payload = json.loads(candidate)
                break
            except Exception:
                pass
        if not isinstance(payload, dict):
            lines_out.append("Could not parse IPS JSON")
            continue
        lines_out.append(f"exception: {payload.get('exception')}")
        lines_out.append(f"termination: {payload.get('termination')}")
        lines_out.append(f"asi: {payload.get('asi')}")
        ft = payload.get("faultingThread", 0)
        threads = payload.get("threads", [])
        images = payload.get("usedImages", [])
        if 0 <= ft < len(threads):
            th = threads[ft]
            lines_out.append(f"faultingThread={ft} name={th.get('name')} queue={th.get('queue')}")
            for idx, fr in enumerate(th.get("frames", [])[:40]):
                img_idx = fr.get("imageIndex")
                img_name = images[img_idx].get("name") if isinstance(img_idx, int) and 0 <= img_idx < len(images) else f"img#{img_idx}"
                sym = fr.get("symbol", "<unknown>")
                off = fr.get("symbolLocation", fr.get("imageOffset", "?"))
                lines_out.append(f"  #{idx:02d} {img_name}: {sym} + {off}")
    summary_path.write_text("\n".join(lines_out) + "\n", encoding="utf-8")


def _run_trial(
    label: str,
    trial: int,
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    out_dir: Path,
    ips_dir: Path,
    timeout: int = 240,
) -> dict[str, object]:
    before_ips = _snapshot_ips()
    t0 = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
        rc = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        rc = -9
        stdout = (exc.stdout or b"").decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = (exc.stderr or b"").decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    dt = round(time.monotonic() - t0, 3)

    new_ips: list[str] = []
    if rc != 0 and sys.platform == "darwin":
        time.sleep(3.0)
        after_ips = _snapshot_ips()
        for p in sorted(after_ips - before_ips):
            dest = ips_dir / f"{label}__t{trial}__{p.name}"
            try:
                shutil.copy2(p, dest)
                new_ips.append(dest.name)
            except Exception as exc:
                new_ips.append(f"copy_error:{exc}")

    log_name = f"{label}__t{trial}.log"
    (out_dir / log_name).write_text(
        f"label={label} trial={trial} cwd={cwd} rc={rc} sig={_signal_name(rc)} timed_out={timed_out} dt={dt}s\n"
        f"ips={new_ips}\n--- STDOUT ---\n{stdout}\n--- STDERR ---\n{stderr}\n",
        encoding="utf-8",
    )
    row = {
        "label": label,
        "trial": trial,
        "cwd": str(cwd),
        "exit_code": rc,
        "signal": _signal_name(rc),
        "timed_out": timed_out,
        "duration_s": dt,
        "new_ips_files": ";".join(new_ips),
        "log_file": log_name,
    }
    print(f"[ci_shell_ab] {label} t{trial}: rc={rc} sig={row['signal']} dt={dt}s ips={new_ips}", flush=True)
    return row


def _base_ci_env(*, resource_warning: bool = True) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    env["CHESS_AND_CHAINS_REQUIRE_DISPLAY"] = "1"
    env["PYTHONFAULTHANDLER"] = "1"
    env.pop("PYTHONUNBUFFERED", None)
    if resource_warning:
        env["PYTHONWARNINGS"] = "error::ResourceWarning"
    else:
        env.pop("PYTHONWARNINGS", None)
    return env


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("cold-first", "ab-matrix"), required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ips_dir = out_dir / "ips"
    ips_dir.mkdir(exist_ok=True)
    repo_root = Path(args.repo_root).resolve()

    rows: list[dict[str, object]] = []
    if args.phase == "cold-first":
        rows.append(
            _run_trial(
                "cold_first_ci_shell",
                1,
                [sys.executable, "scripts/ci_tests.py", "gui", "--group", "shell"],
                repo_root,
                _base_ci_env(resource_warning=True),
                out_dir,
                ips_dir,
                timeout=300,
            )
        )
    else:
        # B1: Exact CI shell (5 trials)
        for t in range(1, 6):
            rows.append(
                _run_trial(
                    "B1_exact_ci_shell",
                    t,
                    [sys.executable, "scripts/ci_tests.py", "gui", "--group", "shell"],
                    repo_root,
                    _base_ci_env(resource_warning=True),
                    out_dir,
                    ips_dir,
                )
            )

        # B2: Same 6 modules via ci_tests.GuiTimingResult with arm_watchdog=False
        no_wd_code = (
            "import sys, unittest; from pathlib import Path; sys.path.insert(0, '.'); "
            "from scripts import ci_tests; "
            "mods = ci_tests.GUI_GROUPS['shell']; "
            "tests = unittest.defaultTestLoader.loadTestsFromNames([f'tests.{m}' for m in mods]); "
            "cls = type('NoWd', (ci_tests.GuiTimingResult,), {'group_label': 'shell', 'arm_watchdog': False}); "
            "res = unittest.TextTestRunner(verbosity=2, resultclass=cls).run(tests); "
            "ec, _ = ci_tests.evaluate_test_result(res, expected_tests=tests.countTestCases()); "
            "sys.exit(ec)"
        )
        for t in range(1, 4):
            rows.append(
                _run_trial(
                    "B2_no_watchdog",
                    t,
                    [sys.executable, "-c", no_wd_code],
                    repo_root,
                    _base_ci_env(resource_warning=True),
                    out_dir,
                    ips_dir,
                )
            )

        # B3: Watchdog armed, ONLY test_glide_shell_integration
        wd_one_code = (
            "import faulthandler, sys, unittest; sys.path.insert(0, '.'); "
            "from scripts import ci_tests; "
            "tests = unittest.defaultTestLoader.loadTestsFromNames(['tests.test_glide_shell_integration']); "
            "cls = type('WdOne', (ci_tests.GuiTimingResult,), {'group_label': 'shell', 'arm_watchdog': True}); "
            "try: res = unittest.TextTestRunner(verbosity=2, resultclass=cls).run(tests)\n"
            "finally: faulthandler.cancel_dump_traceback_later()\n"
            "ec, _ = ci_tests.evaluate_test_result(res, expected_tests=tests.countTestCases()); "
            "sys.exit(ec)"
        )
        for t in range(1, 4):
            rows.append(
                _run_trial(
                    "B3_watchdog_single_mod",
                    t,
                    [sys.executable, "-c", wd_one_code],
                    repo_root,
                    _base_ci_env(resource_warning=True),
                    out_dir,
                    ips_dir,
                )
            )

        # B4: Exact CI shell WITHOUT PYTHONWARNINGS=error::ResourceWarning
        for t in range(1, 4):
            rows.append(
                _run_trial(
                    "B4_no_resource_warning",
                    t,
                    [sys.executable, "scripts/ci_tests.py", "gui", "--group", "shell"],
                    repo_root,
                    _base_ci_env(resource_warning=False),
                    out_dir,
                    ips_dir,
                )
            )

        # B5 & B6: Worktrees for main and cc12da37
        tmp_base = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
        for label, sha in (
            ("B5_main_e54893cd", "e54893cd715d5a1029dde506055d49aafc696429"),
            ("B6_cc12da37", "cc12da37e63f60b4a68f7221acbc13a87d384b3f"),
        ):
            wt = tmp_base / f"wt_{sha[:8]}"
            if wt.exists():
                shutil.rmtree(wt, ignore_errors=True)
            add = subprocess.run(["git", "-C", str(repo_root), "worktree", "add", "--detach", str(wt), sha], capture_output=True, text=True)
            if add.returncode != 0:
                print(f"[ci_shell_ab] worktree {sha} failed: {add.stderr}", flush=True)
                continue
            try:
                for t in (1, 2):
                    rows.append(
                        _run_trial(
                            label,
                            t,
                            [sys.executable, "scripts/ci_tests.py", "gui", "--group", "shell"],
                            wt,
                            _base_ci_env(resource_warning=True),
                            out_dir,
                            ips_dir,
                        )
                    )
            finally:
                subprocess.run(["git", "-C", str(repo_root), "worktree", "remove", "--force", str(wt)], capture_output=True)

    _parse_ips_files(ips_dir, out_dir / "parsed_ips_summary.txt")
    if rows:
        with (out_dir / "ab_matrix.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    (out_dir / "ab_matrix.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
