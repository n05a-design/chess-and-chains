"""Run project-independent and ChessApp minimal reproduction variants in isolated subprocesses."""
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


VARIANTS: list[tuple[str, str, str]] = [
    (
        "A_pure_tk",
        "Pure tkinter: 15x Tk() + withdraw + update + destroy + gc.collect",
        """
import gc, tkinter as tk
for i in range(15):
    r = tk.Tk()
    r.withdraw()
    r.update()
    r.destroy()
    del r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "B_tk_ttk_clam",
        "Tk + ttk clam style + flush_legacy_ttk_events + destroy + gc.collect",
        """
import gc, tkinter as tk
from tkinter import ttk
from chess_and_chains.ui.theme import flush_legacy_ttk_events
for i in range(15):
    r = tk.Tk()
    r.withdraw()
    s = ttk.Style(r)
    if "clam" in s.theme_names():
        s.theme_use("clam")
    s.configure("Glide.TFrame", background="#112233")
    r.update_idletasks()
    flush_legacy_ttk_events(r)
    r.destroy()
    del s, r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "C_deiconify_geom",
        "Tk() + deiconify + geometry(860x700) + update + destroy + gc.collect",
        """
import gc, tkinter as tk
for i in range(15):
    r = tk.Tk()
    r.deiconify()
    r.geometry("860x700")
    r.update()
    r.destroy()
    del r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "D_menubar_nsmenu",
        "Tk() + Menu cascades attached via config(menu=...) + deiconify + update + destroy + gc.collect",
        """
import gc, tkinter as tk
for i in range(15):
    r = tk.Tk()
    mb = tk.Menu(r)
    m1 = tk.Menu(mb, tearoff=0)
    m1.add_command(label="New", command=lambda: None)
    m1.add_command(label="Quit", command=r.destroy)
    mb.add_cascade(label="File", menu=m1)
    r.config(menu=mb)
    r.deiconify()
    r.update()
    r.destroy()
    del m1, mb, r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "E1_mac_quit_leaked",
        "Tk() + createcommand(::tk::mac::Quit, closure) WITHOUT deletecommand + deiconify + update + destroy + gc.collect",
        """
import gc, weakref, tkinter as tk
refs = []
for i in range(15):
    r = tk.Tk()
    refs.append(weakref.ref(r))
    if r.tk.call("tk", "windowingsystem") == "aqua":
        r.createcommand("::tk::mac::Quit", lambda *_a, _r=r: _r.destroy())
    r.deiconify()
    r.update()
    r.destroy()
    del r
    gc.collect()
    alive = sum(1 for x in refs if x() is not None)
    print(f"round {i+1}/15 ok (alive_roots={alive})", flush=True)
""",
    ),
    (
        "E2_mac_quit_delete_no_trace",
        "Tk() + createcommand(::tk::mac::Quit) + deletecommand BEFORE destroy (NO trace) + gc.collect",
        """
import gc, weakref, tkinter as tk
refs = []
for i in range(15):
    r = tk.Tk()
    refs.append(weakref.ref(r))
    if r.tk.call("tk", "windowingsystem") == "aqua":
        r.createcommand("::tk::mac::Quit", lambda *_a, _r=r: _r.destroy())
    r.deiconify()
    r.update()
    if r.tk.call("tk", "windowingsystem") == "aqua" and r.tk.call("info", "commands", "::tk::mac::Quit"):
        r.tk.deletecommand("::tk::mac::Quit")
    r.destroy()
    del r
    gc.collect()
    alive = sum(1 for x in refs if x() is not None)
    print(f"round {i+1}/15 ok (alive_roots={alive})", flush=True)
""",
    ),
    (
        "E3_mac_quit_delete_with_trace",
        "Exact CC42 pattern: createcommand(::tk::mac::Quit) + trace add command delete + deletecommand BEFORE destroy + gc.collect",
        """
import gc, weakref, tkinter as tk
refs = []
for i in range(15):
    r = tk.Tk()
    refs.append(weakref.ref(r))
    flag = [False]
    if r.tk.call("tk", "windowingsystem") == "aqua":
        r.createcommand("::tk::mac::Quit", lambda *_a, _r=r: _r.destroy())
        flag[0] = True
        def lost(*_a, _f=flag):
            _f[0] = False
        r.tk.call("trace", "add", "command", "::tk::mac::Quit", "delete", r.register(lost))
    r.deiconify()
    r.update()
    if flag[0] and r.tk.call("info", "commands", "::tk::mac::Quit"):
        r.tk.deletecommand("::tk::mac::Quit")
        flag[0] = False
    r.destroy()
    del r
    gc.collect()
    alive = sum(1 for x in refs if x() is not None)
    print(f"round {i+1}/15 ok (alive_roots={alive})", flush=True)
""",
    ),
    (
        "E4_mac_quit_destroy_then_gc",
        "createcommand + trace, NO deletecommand, destroy() + gc.collect()",
        """
import gc, weakref, tkinter as tk
refs = []
for i in range(15):
    r = tk.Tk()
    refs.append(weakref.ref(r))
    if r.tk.call("tk", "windowingsystem") == "aqua":
        r.createcommand("::tk::mac::Quit", lambda *_a, _r=r: _r.destroy())
        r.tk.call("trace", "add", "command", "::tk::mac::Quit", "delete", r.register(lambda *_a: None))
    r.deiconify()
    r.update()
    r.destroy()
    del r
    gc.collect()
    alive = sum(1 for x in refs if x() is not None)
    print(f"round {i+1}/15 ok (alive_roots={alive})", flush=True)
""",
    ),
    (
        "F_theme_fonts",
        "Tk() + ttk clam + tkfont.Font + deiconify + update + destroy + gc.collect",
        """
import gc, tkinter as tk, tkinter.font as tkfont
from tkinter import ttk
for i in range(15):
    r = tk.Tk()
    s = ttk.Style(r)
    if "clam" in s.theme_names():
        s.theme_use("clam")
    f = tkfont.Font(root=r, family="Helvetica", size=14, weight="bold")
    lbl = ttk.Label(r, text="Hello", font=f)
    lbl.pack()
    r.deiconify()
    r.update()
    r.destroy()
    del lbl, f, s, r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "G_deiconify_alternating_update",
        "Alternating: even rounds deiconify without update then destroy+gc; odd rounds deiconify+update+destroy+gc",
        """
import gc, tkinter as tk
for i in range(15):
    r = tk.Tk()
    r.deiconify()
    if i % 2 == 1:
        r.update()
    r.destroy()
    del r
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "H_glide_shell_host",
        "Neutral glide_shell AppHost + install_close + attach_menubar + deletecommand(::tk::mac::Quit) + shutdown + gc.collect",
        """
import gc, tkinter as tk
from glide_shell import app_host, window_lifetime
for i in range(15):
    host = app_host.AppHost()
    r = host.create_root()
    plat = app_host.platform_of(r.tk.call("tk", "windowingsystem"))
    mb = tk.Menu(r)
    m = tk.Menu(mb, tearoff=0)
    m.add_command(label="Quit", command=host.shutdown)
    mb.add_cascade(label="File", menu=m)
    app_host.attach_menubar(r, mb)
    installed = app_host.install_close(r, host.shutdown, plat)
    r.deiconify()
    r.update()
    if installed and r.tk.call("info", "commands", "::tk::mac::Quit"):
        r.tk.deletecommand("::tk::mac::Quit")
    host.shutdown()
    del m, mb, r, host
    gc.collect()
    print(f"round {i+1}/15 ok", flush=True)
""",
    ),
    (
        "I1_chessapp_pr113",
        "ChessApp(root) + deiconify + geometry(860x700) + update + close + gc.collect (12 rounds)",
        """
import gc, tempfile, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import ChessApp
from tests import tk_support  # ensures isolate_local_resources()
for i in range(12):
    with tempfile.TemporaryDirectory() as tmp:
        r = tk.Tk()
        r.withdraw()
        app = ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
        r.deiconify()
        r.geometry("860x700")
        r.update()
        app.close()
        del app, r
        gc.collect()
        print(f"round {i+1}/12 ok", flush=True)
""",
    ),
    (
        "I2_chessapp_no_quit_delete",
        "ChessApp(root) with _mac_quit_installed=False before close() (simulates Main retention)",
        """
import gc, tempfile, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import ChessApp
from tests import tk_support
for i in range(12):
    with tempfile.TemporaryDirectory() as tmp:
        r = tk.Tk()
        r.withdraw()
        app = ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
        r.deiconify()
        r.geometry("860x700")
        r.update()
        app._mac_quit_installed = False
        app.close()
        del app, r
        gc.collect()
        print(f"round {i+1}/12 ok", flush=True)
""",
    ),
    (
        "I3_chessapp_delete_no_trace",
        "ChessApp(root) skipping ONLY trace add command ::tk::mac::Quit delete, still calling deletecommand",
        """
import gc, tempfile, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui import app as app_mod
from glide_shell import app_host
from tests import tk_support

orig_install = app_host.install_close
for i in range(12):
    with tempfile.TemporaryDirectory() as tmp:
        r = tk.Tk()
        r.withdraw()
        # Monkeypatch app.py's trace call by clearing _mac_quit_installed after install_close? No, we want deletecommand WITHOUT trace:
        app = app_mod.ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
        # Remove the Tcl command delete trace right away so deletecommand runs without trace firing
        if r.tk.call("tk", "windowingsystem") == "aqua":
            traces = r.tk.splitlist(r.tk.call("trace", "info", "command", "::tk::mac::Quit"))
            for t in traces:
                op, cb = r.tk.splitlist(t)
                r.tk.call("trace", "remove", "command", "::tk::mac::Quit", op, cb)
        r.deiconify()
        r.geometry("860x700")
        r.update()
        app.close()
        del app, r
        gc.collect()
        print(f"round {i+1}/12 ok", flush=True)
""",
    ),
    (
        "I4_chessapp_no_gc_collect",
        "ChessApp(root) with gc.disable() and NO gc.collect() (isolates Tcl_DeleteInterp timing)",
        """
import gc, tempfile, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import ChessApp
from tests import tk_support
gc.disable()
for i in range(12):
    with tempfile.TemporaryDirectory() as tmp:
        r = tk.Tk()
        r.withdraw()
        app = ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
        r.deiconify()
        r.geometry("860x700")
        r.update()
        app.close()
        del app, r
        print(f"round {i+1}/12 ok", flush=True)
""",
    ),
    (
        "I5_chessapp_withdraw_then_deiconify",
        "8 rounds ChessApp withdrawn + close + gc.collect, then 1 round deiconify + apply_theme + geometry(860x700) + update",
        """
import gc, tempfile, tkinter as tk
from pathlib import Path
from chess_and_chains.storage import DataLayout
from chess_and_chains.ui.app import ChessApp
from tests import tk_support
for i in range(8):
    with tempfile.TemporaryDirectory() as tmp:
        r = tk.Tk()
        r.withdraw()
        app = ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
        app.close()
        del app, r
        gc.collect()
        print(f"withdrawn {i+1}/8 ok", flush=True)
with tempfile.TemporaryDirectory() as tmp:
    r = tk.Tk()
    r.withdraw()
    app = ChessApp(r, data_layout=DataLayout(Path(tmp) / "data"), locale="en")
    r.deiconify()
    app.apply_theme("light", persist=False)
    r.geometry("860x700")
    r.update()
    print("deiconify update ok", flush=True)
    app.close()
    del app, r
    gc.collect()
""",
    ),
]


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ips_dir = out_dir / "ips"
    ips_dir.mkdir(exist_ok=True)

    env = dict(os.environ)
    env["PYTHONFAULTHANDLER"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env.setdefault("PYTHONPATH", "src")
    if "." not in env["PYTHONPATH"].split(os.pathsep):
        env["PYTHONPATH"] = f"{env['PYTHONPATH']}{os.pathsep}."

    results = []
    for name, desc, code in VARIANTS:
        before_ips = _snapshot_ips()
        t0 = time.monotonic()
        timed_out = False
        try:
            proc = subprocess.run(
                [sys.executable, "-X", "faulthandler", "-u", "-c", code],
                env=env,
                capture_output=True,
                text=True,
                timeout=45,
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

        new_ips: list[str] = []
        if rc != 0 and sys.platform == "darwin":
            time.sleep(2.0)
            after_ips = _snapshot_ips()
            for p in sorted(after_ips - before_ips):
                dest = ips_dir / f"{name}__{p.name}"
                try:
                    shutil.copy2(p, dest)
                    new_ips.append(dest.name)
                except Exception as exc:
                    new_ips.append(f"copy_error:{exc}")

        (out_dir / f"{name}.log").write_text(
            f"=== {name} ===\n{desc}\nrc={rc} signal={_signal_name(rc)} timed_out={timed_out} duration={dt}s\n"
            f"--- STDOUT ---\n{stdout}\n--- STDERR ---\n{stderr}\n",
            encoding="utf-8",
        )
        entry = {
            "variant": name,
            "description": desc,
            "exit_code": rc,
            "signal": _signal_name(rc),
            "timed_out": timed_out,
            "duration_s": dt,
            "new_ips_files": new_ips,
            "stdout_tail": stdout.splitlines()[-8:],
            "stderr_tail": stderr.splitlines()[-15:],
        }
        results.append(entry)
        print(f"[minimal_repros] {name}: rc={rc} sig={entry['signal']} dt={dt}s ips={new_ips}", flush=True)

    (out_dir / "minimal_repros.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
