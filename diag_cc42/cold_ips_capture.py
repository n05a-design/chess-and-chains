"""Cold-first CI shell runner with 25-second .ips crash report polling and parser."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


REPORT_DIRS = (
    Path.home() / "Library" / "Logs" / "DiagnosticReports",
    Path.home() / "Library" / "Logs" / "DiagnosticReports" / "Retired",
    Path("/Library/Logs/DiagnosticReports"),
)


def _signal_name(rc: int) -> str:
    if rc >= 0:
        return "NONE"
    sig = -rc
    try:
        return signal.Signals(sig).name
    except ValueError:
        return f"SIG_{sig}"


def _snapshot_reports() -> set[Path]:
    found: set[Path] = set()
    for d in REPORT_DIRS:
        if d.is_dir():
            for p in d.iterdir():
                if p.suffix in (".ips", ".crash"):
                    found.add(p)
    return found


def _parse_ips(p: Path) -> str:
    lines_out = [f"=== {p.name} ==="]
    raw = p.read_text(encoding="utf-8", errors="replace")
    raw_lines = raw.splitlines()
    header = None
    payload = None
    try:
        header = json.loads(raw_lines[0])
    except Exception:
        pass
    for candidate in ("\n".join(raw_lines[1:]), raw):
        try:
            payload = json.loads(candidate)
            break
        except Exception:
            pass
    if isinstance(header, dict):
        lines_out.append(f"header: {json.dumps(header)}")
    if not isinstance(payload, dict):
        lines_out.append("Could not parse IPS JSON payload")
        return "\n".join(lines_out)

    for key in ("bug_type", "captureTime", "osVersion", "procName", "procPath", "exception", "termination", "asi", "faultingThread"):
        if key in payload:
            lines_out.append(f"{key}: {json.dumps(payload[key])}")

    threads = payload.get("threads", [])
    images = payload.get("usedImages", [])
    ft = payload.get("faultingThread", 0)

    def fmt_frame(idx: int, fr: dict) -> str:
        img_idx = fr.get("imageIndex")
        img_name = images[img_idx].get("name") if isinstance(img_idx, int) and 0 <= img_idx < len(images) else f"img#{img_idx}"
        sym = fr.get("symbol", "<unknown>")
        loc = fr.get("symbolLocation", "")
        off = fr.get("imageOffset", "?")
        return f"  #{idx:02d} {img_name}: {sym} + {loc} [imageOffset={off}]"

    if 0 <= ft < len(threads):
        th = threads[ft]
        lines_out.append(f"--- Faulting Thread {ft} (name={th.get('name')}, queue={th.get('queue')}, triggered={th.get('triggered')}) ---")
        for idx, fr in enumerate(th.get("frames", [])[:60]):
            lines_out.append(fmt_frame(idx, fr))

    for tidx, th in enumerate(threads):
        if tidx == ft:
            continue
        lines_out.append(f"--- Thread {tidx} (name={th.get('name')}, queue={th.get('queue')}) ---")
        for idx, fr in enumerate(th.get("frames", [])[:20]):
            lines_out.append(fmt_frame(idx, fr))

    lines_out.append("--- Relevant usedImages ---")
    for idx, img in enumerate(images):
        name = str(img.get("name", ""))
        path = str(img.get("path", ""))
        if any(k in (name + path).lower() for k in ("python", "tcl", "tk", "appkit", "coregraphics", "foundation", "objc", "quartzcore", "hitoolbox", "skylight")):
            lines_out.append(f"  [{idx}] {name} {img.get('version', '')} {path}")

    return "\n".join(lines_out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    crash_dir = out_dir / "crash_reports"
    crash_dir.mkdir(exist_ok=True)

    before = _snapshot_reports()
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    env["PYTHONWARNINGS"] = "error::ResourceWarning"
    env["CHESS_AND_CHAINS_REQUIRE_DISPLAY"] = "1"
    env["PYTHONFAULTHANDLER"] = "1"
    env.pop("PYTHONUNBUFFERED", None)

    t0 = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, "scripts/ci_tests.py", "gui", "--group", "shell"],
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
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

    (out_dir / "cold_first.log").write_text(
        f"rc={rc} sig={_signal_name(rc)} timed_out={timed_out} dt={dt}s\n"
        f"--- STDOUT ---\n{stdout}\n--- STDERR ---\n{stderr}\n",
        encoding="utf-8",
    )

    harvested: list[str] = []
    if rc != 0 and sys.platform == "darwin":
        deadline = time.monotonic() + 25.0
        new_files: list[Path] = []
        while time.monotonic() < deadline:
            after = _snapshot_reports()
            diff = sorted(after - before)
            if diff:
                time.sleep(2.0)
                new_files = sorted(_snapshot_reports() - before)
                break
            time.sleep(1.0)
        for p in new_files:
            dest = crash_dir / p.name
            try:
                shutil.copy2(p, dest)
                harvested.append(dest.name)
            except Exception as exc:
                harvested.append(f"copy_error:{exc}")

    parsed_blocks: list[str] = []
    for p in sorted(crash_dir.glob("*.ips")):
        parsed_blocks.append(_parse_ips(p))
    summary = "\n\n".join(parsed_blocks) if parsed_blocks else "No .ips files harvested.\n"
    (out_dir / "parsed_crash_summary.txt").write_text(summary, encoding="utf-8")

    meta = {
        "exit_code": rc,
        "signal": _signal_name(rc),
        "timed_out": timed_out,
        "duration_s": dt,
        "harvested": harvested,
        "before_count": len(before),
    }
    (out_dir / "cold_first.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta), flush=True)
    print(summary, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
