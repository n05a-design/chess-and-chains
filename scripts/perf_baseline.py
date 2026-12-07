#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Reproducible V0.5.0 performance benchmark (Package E: E1 First-Start, E2 Restart, E3 Dashboard).

Runs against the real staged offline bundle (Stockfish 19 + NNUE + 20,000 Lichess puzzles)
in fresh isolated temporary profiles and prints machine-readable JSON including commit SHA,
environment metadata, per-run measurements and min/median/max spread across ``--runs N``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

_T_IMPORT = time.perf_counter()
from chess_and_chains.application.viewmodels import build_dashboard_view  # noqa: E402
from chess_and_chains.chess import ChessGame, to_fen  # noqa: E402
from chess_and_chains.chess.positions import PositionDraft  # noqa: E402
from chess_and_chains.engines.registry import EngineRegistry  # noqa: E402
from chess_and_chains.engines.uci import UCIEngine  # noqa: E402
from chess_and_chains.puzzles import PackLibrary  # noqa: E402
from chess_and_chains.resources.bundled import discover_bundle  # noqa: E402
from chess_and_chains.resources.provisioning import provision_engine, provision_puzzle_pack  # noqa: E402
from chess_and_chains.storage import DataLayout, Database  # noqa: E402
from chess_and_chains.ui.app import ChessApp  # noqa: E402
_IMPORT_MS = round((time.perf_counter() - _T_IMPORT) * 1000.0, 2)


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000.0, 2)


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def run_once(*, include_ui: bool = True) -> dict[str, object]:
    t0 = time.perf_counter()
    lookup = discover_bundle()
    bundle = lookup.bundle
    if bundle is None or not bundle.usable or bundle.engine is None or bundle.puzzle_pack is None:
        raise RuntimeError("Staged offline bundle not found or incomplete. Run scripts/stage_offline_bundle.py first.")

    rec: dict[str, object] = {
        "bundle_discover_ms": _ms(t0),
        "resource_revision": bundle.resource_revision,
        "engine_sha256": bundle.engine.sha256,
        "puzzles_sha256": bundle.puzzle_pack.puzzles_sha256,
    }

    with tempfile.TemporaryDirectory(prefix="cc_perf_") as tmp:
        layout = DataLayout(Path(tmp) / "data")
        t0 = time.perf_counter()
        db = Database.open(layout.database)
        rec["e1_db_init_ms"] = _ms(t0)

        registry = EngineRegistry(layout.engine_registry)
        library = PackLibrary(layout.packs)

        t0 = time.perf_counter()
        eng_id, _sel_e, eng_probs = provision_engine(bundle, registry, None)
        rec["e1_provision_engine_and_nnue_ms"] = _ms(t0)
        if eng_probs:
            raise RuntimeError(f"Engine provisioning failed: {eng_probs}")

        t0 = time.perf_counter()
        pack_id, _sel_p, pack_probs = provision_puzzle_pack(bundle, library, None)
        rec["e1_provision_20k_pack_ms"] = _ms(t0)
        if pack_probs or pack_id is None:
            raise RuntimeError(f"Pack provisioning failed: {pack_probs}")

        t0 = time.perf_counter()
        indexed = library.open_catalog(pack_id)
        rec["e1_load_indexed_20k_ms"] = _ms(t0)
        rec["e1_pack_count"] = indexed.manifest.count

        t0 = time.perf_counter()
        engine = UCIEngine([str(bundle.engine.executable)])
        engine.start()
        if bundle.engine.nnue is not None:
            engine.set_option("EvalFile", str(bundle.engine.nnue))
        engine.is_ready()
        rec["e1_stockfish_uci_ready_ms"] = _ms(t0)

        game = ChessGame()
        t0 = time.perf_counter()
        engine.set_position(fen=to_fen(game.state))
        engine.go_movetime(200, game.rules.legal_moves(game.state))
        rec["e1_first_bot_move_200ms_ms"] = _ms(t0)

        game.play_uci("e2e4")
        t0 = time.perf_counter()
        engine.set_position(fen=to_fen(game.state))
        engine.go_movetime(250, game.rules.legal_moves(game.state))
        rec["e1_first_analysis_250ms_ms"] = _ms(t0)
        engine.close()

        for i in range(30):
            g = ChessGame()
            g.play_uci("e2e4")
            g.play_uci("e7e5")
            db.save_game(g, mode="local", headers={"White": f"Player{i}", "Black": "Stockfish 19"})
        for i in range(10):
            db.save_position(PositionDraft.from_fen("8/8/4k3/8/8/4K3/4P3/8 w - - 0 1"), title=f"Endgame {i}")

        t0 = time.perf_counter()
        provision_engine(bundle, registry, eng_id)
        rec["e2_reprovision_engine_ms"] = _ms(t0)

        t0 = time.perf_counter()
        provision_puzzle_pack(bundle, library, pack_id)
        rec["e2_reprovision_pack_ms"] = _ms(t0)

        if include_ui:
            t0 = time.perf_counter()
            root = tk.Tk()
            rec["e1_tk_init_ms"] = _ms(t0)
            fresh = DataLayout(Path(tmp) / "fresh_ui")
            t0 = time.perf_counter()
            app = ChessApp(root, data_layout=fresh, home_on_start=True)
            root.deiconify()
            root.geometry("1280x860")
            root.update()
            rec["e1_app_first_window_ms"] = _ms(t0)
            app.close()

            t0 = time.perf_counter()
            root2 = tk.Tk()
            app2 = ChessApp(root2, data_layout=layout, home_on_start=True)
            root2.deiconify()
            root2.geometry("1280x860")
            root2.update()
            rec["e2_warm_restart_window_ms"] = _ms(t0)

            home = app2._desktop.view("home")
            t0 = time.perf_counter()
            home.refresh()
            root2.update()
            rec["e3_home_refresh_ms"] = _ms(t0)

            t0 = time.perf_counter()
            build_dashboard_view(app2.db)
            rec["e3_build_dashboard_view_ms"] = _ms(t0)

            t0 = time.perf_counter()
            app2.apply_theme("dark", persist=False)
            root2.update()
            rec["e3_theme_switch_dark_ms"] = _ms(t0)

            t0 = time.perf_counter()
            app2.apply_appearance(locale="de", persist=False)
            root2.update()
            rec["e3_locale_switch_de_ms"] = _ms(t0)
            app2.close()

        db.close()
    return rec


def summarize(runs: list[dict[str, object]]) -> dict[str, dict[str, float]]:
    keys = [k for k, v in runs[0].items() if k.endswith("_ms") and isinstance(v, (int, float))]
    summary: dict[str, dict[str, float]] = {}
    for key in keys:
        vals = [float(r[key]) for r in runs]
        summary[key] = {
            "min": round(min(vals), 2),
            "median": round(statistics.median(vals), 2),
            "max": round(max(vals), 2),
            "stdev": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
        }
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3, help="Number of isolated runs (default: 3)")
    parser.add_argument("--no-ui", action="store_true", help="Skip Tk GUI window measurements")
    args = parser.parse_args(argv)
    runs = [run_once(include_ui=not args.no_ui) for _ in range(max(1, args.runs))]
    payload = {
        "commit": _git_sha(),
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "tk": str(tk.TkVersion),
        "import_ms": _IMPORT_MS,
        "runs": runs,
        "summary_ms": summarize(runs),
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
