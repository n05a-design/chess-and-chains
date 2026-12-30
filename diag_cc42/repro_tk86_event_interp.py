"""Deterministic negative & positive proof for Aqua Tk 8.6 _eventInterp UAF and CC42 edge cases."""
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from diag_cc42.cold_ips_capture import _parse_ips, _snapshot_reports


NEGATIVE_CODE = """
import ctypes, gc, tkinter as tk

objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
objc.objc_getClass.argtypes, objc.objc_getClass.restype = [ctypes.c_char_p], ctypes.c_void_p
objc.sel_registerName.argtypes, objc.sel_registerName.restype = [ctypes.c_char_p], ctypes.c_void_p
send_obj = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
    ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value
)
send_void = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)(
    ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value
)
ns_app_cls = objc.objc_getClass(b"NSApplication")
sel_shared = objc.sel_registerName(b"sharedApplication")
sel_main_menu = objc.sel_registerName(b"mainMenu")
sel_update = objc.sel_registerName(b"update")

r1 = tk.Tk()
r1.withdraw()
r1.update()
r1.destroy()
del r1
gc.collect()

for i in range(5):
    churn = ["   #\\n   " * 256 for _ in range(4000)]
    del churn
    gc.collect()
    r2 = tk.Tk()
    r2.withdraw()
    r2.update()
    app = send_obj(ns_app_cls, sel_shared)
    menu = send_obj(app, sel_main_menu)
    print(f"round {i+1}: calling [mainMenu update] (menu={menu})", flush=True)
    if menu:
        send_void(menu, sel_update)
    r2.destroy()
    del r2
    gc.collect()
print("negative_unanchored finished without crashing", flush=True)
"""


POSITIVE_CODE = """
import ctypes, gc, weakref, tkinter as tk

objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
objc.objc_getClass.argtypes, objc.objc_getClass.restype = [ctypes.c_char_p], ctypes.c_void_p
objc.sel_registerName.argtypes, objc.sel_registerName.restype = [ctypes.c_char_p], ctypes.c_void_p
send_obj = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
    ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value
)
send_void = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)(
    ctypes.cast(objc.objc_msgSend, ctypes.c_void_p).value
)
ns_app_cls = objc.objc_getClass(b"NSApplication")
sel_shared = objc.sel_registerName(b"sharedApplication")
sel_main_menu = objc.sel_registerName(b"mainMenu")
sel_update = objc.sel_registerName(b"update")

r1 = tk.Tk()
anchor = r1.tk
ref1 = weakref.ref(r1)
r1.withdraw()
r1.update()
r1.destroy()
del r1
gc.collect()
assert ref1() is None, "anchor = r1.tk must not retain Python tk.Tk root"

for i in range(10):
    churn = ["   #\\n   " * 256 for _ in range(4000)]
    del churn
    gc.collect()
    r = tk.Tk()
    ref = weakref.ref(r)
    r.withdraw()
    r.update()
    app = send_obj(ns_app_cls, sel_shared)
    menu = send_obj(app, sel_main_menu)
    if menu:
        send_void(menu, sel_update)
    r.destroy()
    del r
    gc.collect()
    assert ref() is None, f"root {i+2} was retained"
    if menu:
        send_void(menu, sel_update)
print("positive_anchored passed 11/11 roots, 0 retained tk.Tk", flush=True)
"""


CC42_EDGE_CODE = """
import gc, tempfile, weakref, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import ChessApp
from tests import tk_support  # ensures isolate_local_resources()

with tempfile.TemporaryDirectory() as tmp:
    # 1. Already-destroyed root before app.close()
    r1 = tk.Tk()
    r1.withdraw()
    app1 = ChessApp(r1, data_layout=DataLayout(Path(tmp) / "d1"), locale="en")
    r1.destroy()
    app1.close()
    assert app1._resources_released, "resources must be marked released even if root already destroyed"
    app1.close()  # idempotent second close

    # 2. Replacement ::tk::mac::Quit owner + trace cleanup + weakref release
    r2 = tk.Tk()
    r2.withdraw()
    app2 = ChessApp(r2, data_layout=DataLayout(Path(tmp) / "d2"), locale="en")
    trace_cmd = getattr(app2, "_mac_quit_trace_cmd", None)
    app2_ref = weakref.ref(app2)
    r2.tk.createcommand("::tk::mac::Quit", lambda: "other_owner")
    app2.close()
    assert app2._resources_released
    assert r2.tk.call("::tk::mac::Quit") == "other_owner"
    if trace_cmd:
        assert not r2.tk.call("info", "commands", trace_cmd), f"trace_cmd still registered: {trace_cmd}"
    r2.tk.deletecommand("::tk::mac::Quit")
    del app2
    gc.collect()
    assert app2_ref() is None, "ChessApp retained after close()"
    r2.destroy()
print("cc42_edge_cases passed", flush=True)
"""


def _signal_name(rc: int) -> str:
    if rc >= 0:
        return "NONE"
    try:
        return signal.Signals(-rc).name
    except ValueError:
        return f"SIG_{-rc}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    crash_dir = out_dir / "crash_reports"
    crash_dir.mkdir(exist_ok=True)

    env = dict(os.environ)
    env["PYTHONFAULTHANDLER"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = f"{Path('src').resolve()}{os.pathsep}{Path('.').resolve()}"

    cases = [
        ("negative_unanchored", NEGATIVE_CODE),
        ("positive_anchored", POSITIVE_CODE),
        ("cc42_edge_cases", CC42_EDGE_CODE),
    ]
    results = []
    parsed_blocks = []
    for name, code in cases:
        before = _snapshot_reports()
        t0 = time.monotonic()
        proc = subprocess.run(
            [sys.executable, "-X", "faulthandler", "-u", "-c", code],
            env=env,
            capture_output=True,
            text=True,
            timeout=45,
        )
        dt = round(time.monotonic() - t0, 3)
        harvested = []
        if proc.returncode != 0 and sys.platform == "darwin":
            deadline = time.monotonic() + 15.0
            new_files = []
            while time.monotonic() < deadline:
                diff = sorted(_snapshot_reports() - before)
                if diff:
                    time.sleep(2.0)
                    new_files = sorted(_snapshot_reports() - before)
                    break
                time.sleep(1.0)
            for p in new_files:
                dest = crash_dir / f"{name}__{p.name}"
                shutil.copy2(p, dest)
                harvested.append(dest.name)
                if dest.suffix == ".ips":
                    parsed_blocks.append(_parse_ips(dest))

        (out_dir / f"{name}.log").write_text(
            f"rc={proc.returncode} sig={_signal_name(proc.returncode)} dt={dt}s\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}\n",
            encoding="utf-8",
        )
        entry = {
            "case": name,
            "exit_code": proc.returncode,
            "signal": _signal_name(proc.returncode),
            "duration_s": dt,
            "harvested": harvested,
            "stdout": proc.stdout.strip(),
            "stderr_tail": proc.stderr.splitlines()[-15:],
        }
        results.append(entry)
        print(f"[repro] {name}: rc={proc.returncode} sig={entry['signal']} dt={dt}s ips={harvested}", flush=True)

    (out_dir / "repro_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    summary = "\n\n".join(parsed_blocks) if parsed_blocks else "No .ips files harvested.\n"
    (out_dir / "parsed_crash_summary.txt").write_text(summary, encoding="utf-8")
    print(summary, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
