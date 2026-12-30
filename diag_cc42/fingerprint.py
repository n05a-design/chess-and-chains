"""Collect comprehensive runtime, Tcl/Tk, dyld, and OS fingerprints."""
from __future__ import annotations

import ctypes
import gc
import json
import os
import platform
import subprocess
import sys
import sysconfig
import threading
import tkinter as tk
from pathlib import Path


SAFE_ENV_KEYS = (
    "ImageOS",
    "ImageVersion",
    "RUNNER_OS",
    "RUNNER_ARCH",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TERM",
    "TCL_LIBRARY",
    "TK_LIBRARY",
    "TK_SILENCE_DEPRECATION",
    "PYTHONPATH",
    "PYTHONWARNINGS",
    "PYTHONFAULTHANDLER",
    "CHESS_AND_CHAINS_REQUIRE_DISPLAY",
    "pythonLocation",
    "DISPLAY",
    "DYLD_LIBRARY_PATH",
    "DYLD_FRAMEWORK_PATH",
)


def _run_cmd(cmd: list[str]) -> dict[str, object]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return {"rc": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}
    except Exception as exc:
        return {"error": repr(exc)}


def _loaded_dyld_images() -> list[str]:
    if sys.platform != "darwin":
        return []
    try:
        libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
        libc._dyld_image_count.restype = ctypes.c_uint32
        libc._dyld_get_image_name.argtypes = [ctypes.c_uint32]
        libc._dyld_get_image_name.restype = ctypes.c_char_p
        count = libc._dyld_image_count()
        images = []
        for i in range(count):
            name = libc._dyld_get_image_name(i)
            if name:
                s = name.decode("utf-8", errors="replace")
                if any(k in s.lower() for k in ("tcl", "tk", "python", "appkit", "cocoa", "corefoundation", "coregraphics", "foundation", "quartz", "metal")):
                    images.append(s)
        return images
    except Exception as exc:
        return [f"error: {exc!r}"]


def collect() -> dict[str, object]:
    import _tkinter

    data: dict[str, object] = {
        "platform": {
            "sys_platform": sys.platform,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "uname": list(platform.uname()),
        },
        "python": {
            "version": sys.version,
            "version_info": list(sys.version_info),
            "executable": sys.executable,
            "prefix": sys.prefix,
            "base_prefix": sys.base_prefix,
            "exec_prefix": sys.exec_prefix,
            "sysconfig": sysconfig.get_config_vars(
                "CONFINCLUDEPY",
                "LIBDIR",
                "LDLIBRARY",
                "PYTHONFRAMEWORK",
                "PYTHONFRAMEWORKPREFIX",
                "CONFIG_ARGS",
            ),
        },
        "tkinter_module": {
            "file": getattr(_tkinter, "__file__", None),
            "TCL_VERSION": getattr(_tkinter, "TCL_VERSION", None),
            "TK_VERSION": getattr(_tkinter, "TK_VERSION", None),
        },
        "env_allowlisted": {k: os.environ[k] for k in SAFE_ENV_KEYS if k in os.environ},
        "gc": {
            "enabled": gc.isenabled(),
            "threshold": list(gc.get_threshold()),
            "count": list(gc.get_count()),
        },
        "threads_before_tk": {
            "active_count": threading.active_count(),
            "current": threading.current_thread().name,
            "names": [t.name for t in threading.enumerate()],
        },
    }

    if sys.platform == "darwin":
        data["darwin"] = {
            "sw_vers": _run_cmd(["sw_vers"]),
            "uname_a": _run_cmd(["uname", "-a"]),
            "cpu_brand": _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"]),
            "memsize": _run_cmd(["sysctl", "-n", "hw.memsize"]),
            "otool_tkinter": _run_cmd(["otool", "-L", _tkinter.__file__]) if getattr(_tkinter, "__file__", None) else None,
            "otool_python": _run_cmd(["otool", "-L", sys.executable]),
        }

    root = tk.Tk()
    try:
        root.withdraw()
        data["tk_live"] = {
            "tk_provide": str(root.tk.call("package", "provide", "Tk")),
            "tcl_provide": str(root.tk.call("package", "provide", "Tcl")),
            "patchlevel": str(root.tk.call("info", "patchlevel")),
            "windowingsystem": str(root.tk.call("tk", "windowingsystem")),
            "tcl_library": str(root.tk.call("info", "library")),
            "tk_library": str(root.tk.call("set", "::tk_library")),
            "tk_scaling": float(root.tk.call("tk", "scaling")),
            "screenwidth": int(root.winfo_screenwidth()),
            "screenheight": int(root.winfo_screenheight()),
            "fpixels_1i": float(root.winfo_fpixels("1i")),
            "ttk_themes": list(root.tk.splitlist(root.tk.call("ttk::style", "theme", "names"))),
            "ttk_theme_use": str(root.tk.call("ttk::style", "theme", "use")),
            "tk_mac_commands": list(root.tk.splitlist(root.tk.call("info", "commands", "::tk::mac::*"))),
        }
        data["dyld_loaded_relevant"] = _loaded_dyld_images()
        data["threads_after_tk"] = {
            "active_count": threading.active_count(),
            "names": [t.name for t in threading.enumerate()],
        }
    finally:
        root.destroy()

    return data


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: fingerprint.py <output.json>", file=sys.stderr)
        return 2
    out_path = Path(sys.argv[1])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = collect()
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tk_live = payload.get("tk_live", {})
    print(
        f"Fingerprint written to {out_path}: Python {sys.version.split()[0]}, "
        f"Tk {tk_live.get('tk_provide')}, Tcl {tk_live.get('tcl_provide')}, "
        f"windowing={tk_live.get('windowingsystem')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
