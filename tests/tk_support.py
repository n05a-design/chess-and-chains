"""Own each test's Tk root and clean it up on the Tk thread."""
import gc
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tkinter as tk

from chess_and_chains.ui.theme import flush_legacy_ttk_events

REQUIRE_DISPLAY = os.environ.get("CHESS_AND_CHAINS_REQUIRE_DISPLAY") == "1"

# Machine-local resource sources that must never leak into a test: a staged
# ``build/offline-bundle`` (real Stockfish and puzzle pack) or these variables
# would start asynchronous offline provisioning in every ``launch()`` and turn
# "engine missing" into "checking", with the worker still holding the profile lock
# (WinError 32) when the temporary profile is removed. Tests that exercise the
# provisioning pass their own bundle and patch ``discover_bundle`` explicitly.
LOCAL_RESOURCE_ENV = (
    "CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR",
    "CHESS_AND_CHAINS_RESOURCES_DIR",
    "CHESS_AND_CHAINS_ENGINE_PATH",
    "CHESS_AND_CHAINS_ENGINE",
    "CHESS_AND_CHAINS_PUZZLE_PACK_DIR",
)
USE_LOCAL_RESOURCES = os.environ.get("CHESS_AND_CHAINS_TEST_USE_LOCAL_RESOURCES") == "1"


def isolate_local_resources() -> None:
    """Hide this machine's engines, bundles and packs from the test process (idempotent)."""
    for name in LOCAL_RESOURCE_ENV:
        os.environ.pop(name, None)
    from chess_and_chains.resources.bundled import BundleLookup
    from chess_and_chains.ui import app as app_module

    if getattr(app_module.discover_bundle, "_isolated_for_tests", False):
        return

    def no_bundle(**_kwargs):
        return BundleLookup(None, ())

    no_bundle._isolated_for_tests = True  # type: ignore[attr-defined]
    app_module.discover_bundle = no_bundle


if not USE_LOCAL_RESOURCES:
    isolate_local_resources()


def load_layout_qa(root: Path = Path(__file__).resolve().parents[1]):
    """Load Glide's layout QA module from the pinned checkpoint; a missing or altered file fails."""
    pin = json.loads((root / "GLIDE_INTEGRATION_MANIFEST.json").read_bytes())["layout_qa"]
    path = root / pin["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
        raise RuntimeError(f"{path}: differs from the pinned Glide checkpoint")
    spec = importlib.util.spec_from_file_location("glide_layout_qa", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.QA_CONTRACT_VERSION != pin["contract_version"]:
        raise RuntimeError(f"{path}: contract {module.QA_CONTRACT_VERSION} != {pin['contract_version']}")
    return module


TK_RUNTIME: tuple[str, str, str] | None = None
# Aqua Tk 8.6 binds its process-global TKApplication._eventInterp pointer to
# the first Tcl interpreter created in the process and never clears it when
# Tcl_DeleteInterp runs (CPython #123204). On macOS 26, UIIntelligenceSupport
# asynchronously calls -[NSMenu _simulateOpening:] ->
# -[TKApplication(TKMenus) validateUserInterfaceItem:] -> Tcl_FindCommand on
# that first interpreter. Retaining only the first bare _tkinter.tkapp handle
# until process exit keeps _eventInterp valid across sequential test roots
# without retaining any Tk widget, ChessApp, or subsequent interpreters.
_AQUA_TK86_EVENT_INTERP: object | None = None


def _anchor_aqua_tk86_event_interp(root: tk.Tk) -> None:
    global _AQUA_TK86_EVENT_INTERP
    if _AQUA_TK86_EVENT_INTERP is not None:
        return
    for mod_name in ("tests.tk_support", "tk_support"):
        mod = sys.modules.get(mod_name)
        existing = getattr(mod, "_AQUA_TK86_EVENT_INTERP", None) if mod is not None else None
        if existing is not None:
            _AQUA_TK86_EVENT_INTERP = existing
            return
    if (
        TK_RUNTIME is not None
        and TK_RUNTIME[2] == "aqua"
        and int(root.tk.call("package", "vcompare", TK_RUNTIME[0], "9.0")) < 0
    ):
        _AQUA_TK86_EVENT_INTERP = root.tk


def _destroy_root(root: tk.Tk) -> None:
    try:
        exists = root.winfo_exists()
    except tk.TclError:
        return  # ChessApp.close() may already have destroyed this root.
    if exists:
        try:
            flush_legacy_ttk_events(root)
        finally:
            root.destroy()


def create_root(testcase) -> tk.Tk:
    global TK_RUNTIME, _AQUA_TK86_EVENT_INTERP
    try:
        root = tk.Tk()
    except tk.TclError as error:
        if REQUIRE_DISPLAY:
            raise AssertionError(f"Tk display required but unavailable: {error}") from error
        testcase.skipTest(f"Tk display unavailable: {error}")
    # Cleanups are LIFO. Close the app and destroy the root before collecting
    # widget cycles, so a later bot thread cannot finalize Tk objects from this test.
    testcase.addCleanup(gc.collect)
    testcase.addCleanup(_destroy_root, root)
    root.withdraw()
    if TK_RUNTIME is None:
        TK_RUNTIME = (
            str(root.tk.call("package", "provide", "Tk")),
            str(root.tk.call("info", "patchlevel")),
            str(root.tk.call("tk", "windowingsystem")),
        )
    _anchor_aqua_tk86_event_interp(root)
    return root


UNSCALABLE_FONT_SKIP = "Tk without Xft: core X11 fonts cannot scale named fonts"


def unscalable_font_reason(root: tk.Tk) -> str | None:
    """Name the gap when this Tk build renders text only with core X11 fonts.

    python-build-standalone (uv) ships Tk 9 for Linux without Xft. Every named
    font then falls back to the bitmap font ``fixed`` at one size, so tests of
    font-size proportionality cannot measure anything. Native Aqua/Win32 Tk
    and Xft builds (CI Tk 8.6) return ``None`` and keep the full assertion.
    """
    if str(root.tk.call("tk", "windowingsystem")) != "x11":
        return None
    try:
        backend = str(root.tk.call("::tk::pkgconfig", "get", "fontsystem"))
    except tk.TclError:
        return None
    return None if backend == "xft" else f"{UNSCALABLE_FONT_SKIP} (fontsystem {backend})"
