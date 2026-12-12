#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Phase-separated, reproducible performance measurement (package E).

Complements ``scripts/perf_baseline.py`` (which needs the real staged bundle)
by splitting the first start into its individual phases, measuring each
phase in a fresh interpreter, and adding what the baseline does not cover:

* cold import cost per module (``-X importtime``, lazy-import candidates);
* engine binary hash, NNUE hash, UCI readiness probe, catalogue parse,
  move-line revalidation and SQLite indexing as separate numbers;
* peak resident memory of the app process and of the Stockfish process;
* engine process cost (start, ``isready``, first analysis, close);
* main-window visibility, dashboard operability and Tk event-loop latency
  *while* the first-start provisioning runs in the background;
* restart with the same profile, again in a fresh process;
* repeated dashboard database queries (statement count and time);
* large study trees (import and load);
* piece rendering (SVG or PNG atlas, cold and cached).

Bundle sources:

``--bundle auto``
    Uses ``discover_bundle()`` (``CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR`` or the
    staged ``build/offline-bundle/<platform>``) – the real resources.
``--bundle synthetic --engine PATH [--nnue PATH]``
    Builds a measurement-only bundle under ``build/perf-cache`` from a local
    UCI binary and a deterministic, rule-validated 20,000-puzzle pack made
    from seeded random games. Results are labelled ``synthetic``; they never
    enter a product manifest.

Nothing is downloaded, nothing outside the temporary profiles and the cache
directory is written, and no integrity check is skipped or weakened.

Usage::

    python3 scripts/perf_phases.py --bundle auto --runs 3 --out perf.json
    xvfb-run -a python3 scripts/perf_phases.py --bundle synthetic \
        --engine /path/to/stockfish --runs 3 --out perf.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CACHE = ROOT / "build" / "perf-cache"
RESULT_PREFIX = "PERF_RESULT "
SYNTHETIC_PACK_ID = "lichess-core-20k"
SYNTHETIC_VERSION = "perf-synthetic-1"
SYNTHETIC_SEED = 20261207
PINNED_NNUE_BYTES = 98_511_183  # packaging/offline-resources.json, nn-1a298aa575a0.nnue


# --------------------------------------------------------------------------- helpers

def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000.0, 2)


def _peak_rss_mb() -> float | None:
    try:
        import resource
    except ImportError:  # Windows
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024, 1)


def _proc_peak_rss_mb(pid: int) -> float | None:
    status = Path(f"/proc/{pid}/status")
    try:
        for line in status.read_text().splitlines():
            if line.startswith("VmHWM:"):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        return None
    return None


def _emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload), flush=True)


def _setup_path() -> None:
    for entry in (str(SRC), str(ROOT / "scripts")):
        if entry not in sys.path:
            sys.path.insert(0, entry)


# --------------------------------------------------------------------------- synthetic bundle

def _synthetic_puzzles(count: int, seed: int):
    """Yield rule-validated puzzles cut from seeded random games."""
    _setup_path()
    from chess_and_chains.chess import ChessGame, to_fen
    from chess_and_chains.chess.model import GameStatus
    from chess_and_chains.puzzles.model import Puzzle, ValidationStatus, validate_solution_line

    rng = random.Random(seed)
    themes = ("fork", "pin", "mateIn2", "endgame", "middlegame", "advantage", "crushing", "short", "long")
    made = 0
    game_no = 0
    while made < count:
        game_no += 1
        game = ChessGame(adjudicate_forced_capture_draws=False)
        history = []
        states = []
        for _ply in range(rng.randint(40, 110)):
            if game.outcome().status is not GameStatus.ACTIVE:
                break
            moves = game.rules.legal_moves(game.state)
            if not moves:
                break
            states.append(game.state)
            move = rng.choice(moves)
            history.append(move)
            game.play(move)
        # One puzzle every ~10 plies: FEN before the setup move, 2-8 plies.
        for start in range(12, len(history) - 9, 10):
            if made >= count:
                break
            length = rng.choice((2, 4, 4, 4, 6, 6, 8))
            line = tuple(history[start:start + length])
            state = states[start]
            try:
                validate_solution_line(state, line, game.rules)
            except Exception:  # noqa: BLE001 - line ends the game early; skip it
                continue
            made += 1
            yield Puzzle(
                puzzle_id=f"syn{made:05d}", fen=to_fen(state), setup_move=line[0], solution=line[1:],
                rating=rng.randint(1000, 2800), rating_deviation=rng.randint(60, 120),
                popularity=rng.randint(60, 100), plays=rng.randint(50, 5000),
                themes=tuple(sorted(rng.sample(themes, 2))), source="perf synthetic (seeded random games)",
                validation=ValidationStatus.VALID,
            )


def build_synthetic_bundle(engine: Path, nnue: Path | None, count: int) -> Path:
    _setup_path()
    from chess_and_chains.puzzles.pack import write_pack
    from chess_and_chains.resources.bundled import BUNDLE_KIND, BUNDLE_MANIFEST, file_sha256, platform_key

    root = CACHE / f"bundle-{count}"
    pack_dir = root / "puzzles" / SYNTHETIC_PACK_ID
    if not (pack_dir / "puzzles.jsonl").exists():
        start = time.perf_counter()
        write_pack(pack_dir, _synthetic_puzzles(count, SYNTHETIC_SEED), pack_id=SYNTHETIC_PACK_ID,
                   version=SYNTHETIC_VERSION, source="perf synthetic", license_note="MPL-2.0 measurement fixture")
        print(f"synthetic pack with {count} puzzles built in {_ms(start)} ms", file=sys.stderr)
    target = root / "engine" / "stockfish" / engine.name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.stat().st_size != engine.stat().st_size:
        shutil.copy2(engine, target)
    engine_entry = {
        "name": "Stockfish (measurement)", "version": "measurement", "license": "GPL-3.0-or-later",
        "executable": f"engine/stockfish/{target.name}", "sha256": file_sha256(target),
    }
    if nnue is not None:
        nnue_target = root / "engine" / "stockfish" / nnue.name
        if not nnue_target.exists():
            shutil.copy2(nnue, nnue_target)
        engine_entry.update(nnue=f"engine/stockfish/{nnue.name}", nnue_sha256=file_sha256(nnue_target))
    manifest = {
        "schema": 1, "kind": BUNDLE_KIND, "platform": platform_key(), "resource_revision": "perf-synthetic",
        "engine": engine_entry,
        "puzzle_pack": {
            "id": SYNTHETIC_PACK_ID, "version": SYNTHETIC_VERSION, "count": count,
            "directory": f"puzzles/{SYNTHETIC_PACK_ID}", "puzzles_sha256": file_sha256(pack_dir / "puzzles.jsonl"),
        },
    }
    (root / BUNDLE_MANIFEST).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return root


# --------------------------------------------------------------------------- child phases

def child_core() -> dict:
    """Tk-free first-start phases on a fresh profile, then the restart path."""
    t_import = time.perf_counter()
    _setup_path()
    from chess_and_chains.engines.registry import EngineProfile, EngineRegistry, inspect_engine
    from chess_and_chains.puzzles import PackLibrary
    from chess_and_chains.puzzles.catalog import PuzzleCatalog
    from chess_and_chains.puzzles.pack import read_pack
    from chess_and_chains.resources.bundled import discover_bundle, file_sha256
    from chess_and_chains.resources.provisioning import (
        BUNDLED_ORIGIN, _bundled_options, provision_engine, provision_puzzle_pack,
    )
    from chess_and_chains.storage import DataLayout, Database
    rec: dict[str, object] = {"import_core_ms": _ms(t_import)}

    t0 = time.perf_counter()
    lookup = discover_bundle()
    rec["bundle_discover_ms"] = _ms(t0)
    bundle = lookup.bundle
    if bundle is None or not bundle.usable:
        raise RuntimeError(f"No usable bundle: {lookup.error or (bundle.problems if bundle else 'none')}")
    engine, pack = bundle.engine, bundle.puzzle_pack

    t0 = time.perf_counter()
    file_sha256(engine.executable)
    rec["engine_binary_sha256_ms"] = _ms(t0)
    rec["engine_binary_mb"] = round(engine.executable.stat().st_size / 1e6, 1)
    if engine.nnue is not None:
        t0 = time.perf_counter()
        file_sha256(engine.nnue)
        rec["nnue_sha256_ms"] = _ms(t0)
        rec["nnue_mb"] = round(engine.nnue.stat().st_size / 1e6, 1)
        rec["nnue_source"] = "bundle"
    else:
        # Same byte count as the pinned network: hashing cost depends on size only.
        with tempfile.NamedTemporaryFile(prefix="cc_nnue_size_") as handle:
            handle.write(os.urandom(1 << 20) * (PINNED_NNUE_BYTES >> 20))
            handle.flush()
            t0 = time.perf_counter()
            file_sha256(Path(handle.name))
            rec["nnue_sha256_ms"] = _ms(t0)
        rec["nnue_mb"] = round(PINNED_NNUE_BYTES / 1e6, 1)
        rec["nnue_source"] = "same-size placeholder (bundle has no separate NNUE)"

    profile = EngineProfile(
        "perf-probe", engine.name, engine.executable, origin=BUNDLED_ORIGIN,
        declared_version=engine.version, license_id=engine.license_id,
        configured_options=_bundled_options(engine.nnue),
        resources=(engine.nnue,) if engine.nnue is not None else (),
    )
    t0 = time.perf_counter()
    probe = inspect_engine(profile, timeout=30.0)
    rec["engine_uci_probe_ms"] = _ms(t0)  # includes the probe's own binary/NNUE hashing
    rec["engine_probe_status"] = probe.status.value

    t0 = time.perf_counter()
    file_sha256(pack.directory / "puzzles.jsonl")
    rec["pack_sha256_ms"] = _ms(t0)
    t0 = time.perf_counter()
    read_pack(pack.directory, revalidate=False)
    rec["pack_parse_only_ms"] = _ms(t0)
    t0 = time.perf_counter()
    validated = read_pack(pack.directory, revalidate=True)
    rec["pack_parse_and_revalidate_ms"] = _ms(t0)
    rec["pack_revalidate_only_ms"] = round(rec["pack_parse_and_revalidate_ms"] - rec["pack_parse_only_ms"], 2)
    with tempfile.TemporaryDirectory(prefix="cc_perf_idx_") as tmp:
        t0 = time.perf_counter()
        indexed = PuzzleCatalog.open(pack.directory, Path(tmp) / "cache", pack.pack_id, validated=validated)
        rec["catalog_index_build_ms"] = _ms(t0)
        t0 = time.perf_counter()
        for _ in range(20):
            indexed.catalog.select(theme="fork", minimum=1200)[:50]
        rec["catalog_select_x20_ms"] = _ms(t0)
        if hasattr(indexed.catalog, "close"):
            indexed.catalog.close()
    del validated
    rec["rss_after_phases_mb"] = _peak_rss_mb()

    with tempfile.TemporaryDirectory(prefix="cc_perf_") as tmp:
        layout = DataLayout(Path(tmp) / "data")
        t0 = time.perf_counter()
        db = Database.open(layout.database)
        rec["db_init_ms"] = _ms(t0)
        registry = EngineRegistry(layout.engine_registry)
        library = PackLibrary(layout.packs)
        t0 = time.perf_counter()
        engine_id, _sel, problems = provision_engine(bundle, registry, None, timeout=30.0)
        rec["provision_engine_total_ms"] = _ms(t0)
        if problems:
            raise RuntimeError(f"provision_engine: {problems}")
        t0 = time.perf_counter()
        pack_id, _sel, problems = provision_puzzle_pack(bundle, library, None)
        rec["provision_pack_total_ms"] = _ms(t0)
        if problems:
            raise RuntimeError(f"provision_puzzle_pack: {problems}")
        rec["rss_after_first_start_mb"] = _peak_rss_mb()
        t0 = time.perf_counter()
        provision_engine(bundle, registry, engine_id, timeout=30.0)
        rec["restart_provision_engine_ms"] = _ms(t0)
        t0 = time.perf_counter()
        provision_puzzle_pack(bundle, library, pack_id)
        rec["restart_provision_pack_ms"] = _ms(t0)
        db.close()
    return rec


def child_engine() -> dict:
    """Process cost of the bundled engine: start, readiness, first analysis, close."""
    _setup_path()
    from chess_and_chains.chess import ChessGame, to_fen
    from chess_and_chains.engines.uci import UCIEngine
    from chess_and_chains.resources.bundled import discover_bundle

    bundle = discover_bundle().bundle
    if bundle is None or bundle.engine is None:
        raise RuntimeError("No bundled engine.")
    rec: dict[str, object] = {}
    starts, readies, closes, analyses, rss = [], [], [], [], []
    for _ in range(5):
        engine = UCIEngine([str(bundle.engine.executable)], startup_timeout=30.0, command_timeout=30.0)
        t0 = time.perf_counter()
        engine.start()
        starts.append(_ms(t0))
        t0 = time.perf_counter()
        if bundle.engine.nnue is not None:
            engine.set_option("EvalFile", str(bundle.engine.nnue))
        engine.is_ready()
        readies.append(_ms(t0))
        game = ChessGame()
        game.play_uci("e2e4")
        engine.set_position(fen=to_fen(game.state))
        t0 = time.perf_counter()
        engine.go_movetime(250, game.rules.legal_moves(game.state))
        analyses.append(_ms(t0))
        process = engine._process
        if process is not None:
            rss.append(_proc_peak_rss_mb(process.pid))
        t0 = time.perf_counter()
        engine.close()
        closes.append(_ms(t0))
    rec["engine_start_uciok_ms"] = statistics.median(starts)
    rec["engine_start_uciok_first_ms"] = starts[0]
    rec["engine_isready_ms"] = statistics.median(readies)
    rec["engine_isready_first_ms"] = readies[0]
    rec["engine_first_analysis_250ms_ms"] = statistics.median(analyses)
    rec["engine_close_ms"] = statistics.median(closes)
    values = [value for value in rss if value is not None]
    rec["engine_process_peak_rss_mb"] = max(values) if values else None
    return rec


def child_data() -> dict:
    """Repeated dashboard queries and large study trees (Tk-free)."""
    _setup_path()
    from benchmark_study_restore import make_study
    from chess_and_chains.application.viewmodels import build_dashboard_view
    from chess_and_chains.chess import ChessGame
    from chess_and_chains.storage import DataLayout, Database

    rec: dict[str, object] = {}
    rng = random.Random(SYNTHETIC_SEED)
    with tempfile.TemporaryDirectory(prefix="cc_perf_data_") as tmp:
        layout = DataLayout(Path(tmp) / "data")
        db = Database.open(layout.database)
        for i in range(300):
            game = ChessGame()
            for _ in range(rng.randint(4, 30)):
                moves = game.rules.legal_moves(game.state)
                if not moves:
                    break
                game.play(rng.choice(moves))
            db.save_game(game, mode="local", headers={"White": f"P{i}", "Black": "Stockfish"})
        for i in range(2000):
            db.record_puzzle_attempt(SYNTHETIC_PACK_ID, f"syn{i % 900:05d}", solved=bool(i % 3),
                                     mistakes=i % 2, hints_used=0, duration_ms=8000 + i)
        statements: list[str] = []
        db._conn.set_trace_callback(statements.append)
        t0 = time.perf_counter()
        build_dashboard_view(db)
        rec["dashboard_view_first_ms"] = _ms(t0)
        rec["dashboard_view_sql_statements"] = len(statements)
        samples = []
        for _ in range(20):
            t0 = time.perf_counter()
            build_dashboard_view(db)
            samples.append(_ms(t0))
        db._conn.set_trace_callback(None)
        rec["dashboard_view_repeat_median_ms"] = statistics.median(samples)
        rec["dashboard_profile"] = "300 games, 2000 puzzle attempts"
        db.close()

    for depth in (2, 3):
        with tempfile.TemporaryDirectory(prefix="cc_perf_study_") as tmp:
            t0 = time.perf_counter()
            tree = make_study(depth)
            rec[f"study_d{depth}_build_ms"] = _ms(t0)
            rec[f"study_d{depth}_nodes"] = len(tree.nodes)
            layout = DataLayout(Path(tmp) / "data")
            with Database.open(layout.database) as db:
                t0 = time.perf_counter()
                _, (game_id,) = db.studies.create_from_import("Large study", (tree,))
                rec[f"study_d{depth}_import_ms"] = _ms(t0)
                _clear_notation_cache()
                t0 = time.perf_counter()
                loaded = db.studies.load_game(game_id)
                rec[f"study_d{depth}_load_ms"] = _ms(t0)
                # The study dialog derives the notation again to render the tree.
                t0 = time.perf_counter()
                loaded.notation()
                rec[f"study_d{depth}_render_notation_ms"] = _ms(t0)
                rec[f"study_d{depth}_open_total_ms"] = round(
                    rec[f"study_d{depth}_load_ms"] + rec[f"study_d{depth}_render_notation_ms"], 2)
    rec["rss_peak_mb"] = _peak_rss_mb()
    return rec


def _clear_notation_cache() -> None:
    """Measure cold loads: drop any notation result cached by the import step."""
    from chess_and_chains.chess import studies

    cached = getattr(studies, "_cached_notation", None)
    if cached is not None:
        cached.cache_clear()


def child_study_ui() -> dict:
    """Open deterministic studies through the actual editor on native Tk."""
    _setup_path()
    import sqlite3
    import tkinter as tk
    from contextlib import closing
    from unittest.mock import patch

    from benchmark_study_restore import make_study
    from chess_and_chains.chess import Move, studies
    from chess_and_chains.storage import DataLayout
    from chess_and_chains.storage.studies import StudyRepository
    from chess_and_chains.ui.app import ChessApp
    from chess_and_chains.ui.study_dialog import StudyDialog

    rec = {}
    for depth in (2, 3):
        with tempfile.TemporaryDirectory(prefix="cc_perf_study_ui_") as tmp:
            layout = DataLayout(Path(tmp))
            root = tk.Tk()
            root.geometry("1280x800")
            rec["tk"] = root.tk.call("package", "provide", "Tk")
            app = ChessApp(root, data_layout=layout, locale="en")
            tree = make_study(depth)
            empty = app.db.studies.create("Empty")
            study, (game_id,) = app.db.studies.create_from_import("Synthetic study", (tree,))
            editor = StudyDialog(app, study_id=empty.study_id)
            root.update()
            notation = studies.StudyGame._compute_notation
            play = studies.ChessGame.play
            timings = {}

            def timed_notation(game, *args, **kwargs):
                start = time.perf_counter()
                try:
                    return notation(game, *args, **kwargs)
                finally:
                    timings["validation_and_notation_ms"] = _ms(start)

            def timed_play(game, *args, **kwargs):
                start = time.perf_counter()
                try:
                    return play(game, *args, **kwargs)
                finally:
                    timings["notation_play_ms"] += (time.perf_counter() - start) * 1000

            for mode in ("cold", "warm"):
                editor.open_study(empty.study_id)
                root.update()
                if mode == "cold":
                    _clear_notation_cache()
                timings = {"notation_play_ms": 0.0, "validation_and_notation_ms": 0.0}
                samples = []
                first_response = first_board = tree_ready = None
                tick_job = None
                start = due = 0.0
                board = editor.board.set_position
                interval = 0.010

                def tick():
                    nonlocal due, tick_job
                    now = time.perf_counter()
                    samples.append(max(0.0, (now - due) * 1000))
                    due = now + interval
                    tick_job = root.after(10, tick)

                def visible():
                    nonlocal first_response
                    first_response = _ms(start)

                def valid_board(state, *args):
                    nonlocal first_board
                    board(state, *args)
                    if state is not None and first_board is None:
                        first_board = _ms(start)

                def observe_tree():
                    nonlocal tree_ready
                    if editor.tree.exists(tree.nodes[-1].node_id) and getattr(editor, "_load_request", None) is None:
                        tree_ready = _ms(start)
                        root.after_idle(root.quit)
                    else:
                        root.after(5, observe_tree)

                def open_study():
                    nonlocal start, due, tick_job
                    start = time.perf_counter()
                    due = start + interval
                    tick_job = root.after(10, tick)
                    root.after_idle(visible)
                    editor.open_study(study.study_id, game_id=game_id)
                    root.after(0, observe_tree)

                with (patch.object(studies.StudyGame, "_compute_notation", timed_notation),
                      patch.object(studies.ChessGame, "play", timed_play),
                      patch.object(editor.board, "set_position", valid_board)):
                    timeout_job = root.after(60_000, root.quit)
                    root.after(0, open_study)
                    root.mainloop()
                root.after_cancel(timeout_job)
                root.after_cancel(tick_job)
                if tree_ready is None or first_board is None or first_response is None:
                    raise RuntimeError(f"Study open timed out: {editor.status.cget('text')}")
                elapsed = time.perf_counter() - due
                if elapsed >= 0:
                    samples.append(elapsed * 1000)
                with closing(sqlite3.connect(layout.database)) as reader:
                    phase_start = time.perf_counter()
                    raw = reader.execute(
                        "SELECT node_id,parent_id,move,ordinal,notes FROM study_nodes "
                        "WHERE game_id=? ORDER BY ordinal", (game_id,),
                    ).fetchall()
                    sqlite_ms = _ms(phase_start)
                if len(raw) != len(tree.nodes):
                    raise RuntimeError("Study fixture differs from stored rows")
                frozen = dict(timings)
                phase_start = time.perf_counter()
                nodes = tuple(studies.StudyNode(node_id, parent, Move.from_uci(move) if move else None,
                                                StudyRepository._notes(notes))
                              for node_id, parent, move, _ordinal, notes in raw)
                studies.StudyGame(game_id, tree.initial_fen, tree.tags, tree.result, nodes, tree.original_result)
                ordered = sorted(samples)
                rec[f"d{depth}_{mode}"] = {
                    "nodes": len(tree.nodes), "sqlite_rows_ms": sqlite_ms,
                    "decode_and_construct_ms": _ms(phase_start), **frozen,
                    "first_idle_ms": first_response, "first_board_ms": first_board,
                    "full_tree_ms": tree_ready, "rss_peak_mb": _peak_rss_mb(),
                    "event_p50_ms": statistics.median(ordered),
                    "event_p95_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
                    "event_max_ms": max(ordered), "event_samples": len(ordered),
                }
            editor.window.destroy()
            app.close()
    return rec


def child_ui(t0_wall: float, label: str) -> dict:
    """Launch the real app; measure visibility, operability and loop latency."""
    import threading  # noqa: F401 - imported before Tk for parity with the app
    t_import = time.perf_counter()
    _setup_path()
    import tkinter as tk

    from chess_and_chains.ui import app as app_module
    from chess_and_chains.storage import DataLayout
    rec: dict[str, object] = {"label": label, "import_ui_ms": _ms(t_import),
                              "imports_done_s": round(time.time() - t0_wall, 3)}
    profile = Path(os.environ["PERF_PROFILE_DIR"])
    built: dict[str, object] = {}
    real_init = app_module.ChessApp.__init__

    def timed_init(self, root, *args, **kwargs):
        built["tk_root_s"] = round(time.time() - t0_wall, 3)
        real_init(self, root, *args, **kwargs)
        built["app_built_s"] = round(time.time() - t0_wall, 3)

    app_module.ChessApp.__init__ = timed_init
    app = app_module.launch(mainloop=False, data_layout=DataLayout(profile))
    app_module.ChessApp.__init__ = real_init
    rec.update(built)
    root = app.root
    lateness: list[float] = []
    state: dict[str, object] = {"ticks_from": None}
    period = 20

    def mapped() -> None:
        if "window_visible_s" not in rec and root.winfo_ismapped() and root.winfo_viewable():
            rec["window_visible_s"] = round(time.time() - t0_wall, 3)
            root.after_idle(operable)

    def operable() -> None:
        rec["dashboard_operable_s"] = round(time.time() - t0_wall, 3)
        state["ticks_from"] = time.perf_counter()
        state["expected"] = time.perf_counter() + period / 1000
        root.after(period, tick)
        root.after(50, poll_ready)

    def tick() -> None:
        now = time.perf_counter()
        lateness.append((now - state["expected"]) * 1000)
        state["expected"] = now + period / 1000
        root.after(period, tick)

    def resources_ready() -> bool:
        queue = app._provisioning_queue
        if queue is not None:
            stats = queue.stats()
            if stats["submitted"] > stats["done"] + stats["errors"] + stats["cancelled"] + stats["stale"]:
                return False
        return not app._pack_loading and app.pack.manifest.pack_id != "demo"

    def poll_ready() -> None:
        if resources_ready():
            rec["resources_ready_s"] = round(time.time() - t0_wall, 3)
            rec["offline_problems"] = list(app.offline_problems or ())
            root.after(500, measure_after)
            return
        if time.time() - t0_wall > 600:
            rec["resources_ready_s"] = None
            root.after(10, measure_after)
            return
        root.after(50, poll_ready)

    def measure_after() -> None:
        state["ticks_until"] = time.perf_counter()
        values = sorted(lateness)
        if values:
            rec["loop_ticks"] = len(values)
            rec["loop_lateness_p50_ms"] = round(values[len(values) // 2], 1)
            rec["loop_lateness_p95_ms"] = round(values[int(0.95 * (len(values) - 1))], 1)
            rec["loop_lateness_max_ms"] = round(values[-1], 1)
            rec["loop_stalls_over_100ms"] = sum(1 for v in values if v > 100)
        home = app._desktop.view("home")
        statements: list[str] = []
        if app.db is not None:
            app.db._conn.set_trace_callback(statements.append)
        samples = []
        for _ in range(10):
            t = time.perf_counter()
            home.refresh()
            root.update_idletasks()
            samples.append(_ms(t))
        if app.db is not None:
            app.db._conn.set_trace_callback(None)
        rec["home_refresh_median_ms"] = statistics.median(samples)
        rec["home_refresh_sql_statements_each"] = len(statements) // 10
        rec.update(_measure_pieces(root))
        rec["rss_peak_mb"] = _peak_rss_mb()
        rec["tk_patchlevel"] = root.tk.call("info", "patchlevel")
        app.close()
        try:
            root.destroy()
        except tk.TclError:
            pass

    root.bind("<Map>", lambda _e: root.after_idle(mapped), add="+")
    root.after(10, mapped)
    root.mainloop()
    return rec


def _measure_pieces(root) -> dict:
    from chess_and_chains.chess.model import Color, Piece, PieceType
    from chess_and_chains.ui.pieces import OwnerSvgPieces

    renderer = OwnerSvgPieces()
    pieces = [Piece(color, kind) for color in Color for kind in PieceType]
    out: dict[str, object] = {}
    for label in ("cold", "cached"):
        t = time.perf_counter()
        for size in (56, 72, 96):
            for piece in pieces:
                renderer.photo_image(root, piece, size)
        out[f"pieces_36_images_{label}_ms"] = _ms(t)
    out["pieces_render_path"] = "native-svg" if renderer._native_svg else "png-atlas-fallback"
    return out


def child_importtime() -> dict:
    """Run ``-X importtime`` for the UI entry module and rank the costs."""
    env = dict(os.environ, PYTHONPATH=str(SRC))
    result = subprocess.run(
        [sys.executable, "-X", "importtime", "-c", "import chess_and_chains.ui.app"],
        capture_output=True, text=True, env=env, check=True,
    )
    rows = []
    for line in result.stderr.splitlines():
        if not line.startswith("import time:") or "self [us]" in line:
            continue
        head, cumulative_us, name = line.split("|", 2)
        rows.append((int(head.split(":", 1)[1]), int(cumulative_us), name.rstrip()))
    total = max(row[1] for row in rows)
    top_cumulative = sorted((row for row in rows if row[2].strip().startswith(("chess_and_chains", "glide"))),
                            key=lambda row: -row[1])[:12]
    top_self = sorted(rows, key=lambda row: -row[0])[:12]
    return {
        "import_ui_total_ms": round(total / 1000, 1),
        "import_top_cumulative_project": [[row[2].strip(), round(row[1] / 1000, 1)] for row in top_cumulative],
        "import_top_self_any": [[row[2].strip(), round(row[0] / 1000, 1)] for row in top_self],
    }


CHILDREN = {"core": child_core, "engine": child_engine, "data": child_data, "study_ui": child_study_ui, "importtime": child_importtime}


# --------------------------------------------------------------------------- parent

def _run_child(phase: str, env: dict[str, str], *args: str, xvfb: bool = False) -> dict:
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "--child", phase, *args]
    if xvfb:
        command = ["xvfb-run", "-a", "-s", "-screen 0 1600x1000x24", *command]
    env = dict(env)
    env["PERF_T0"] = repr(time.time())
    result = subprocess.run(command, capture_output=True, text=True, env=env, timeout=1800)
    for line in result.stdout.splitlines():
        if line.startswith(RESULT_PREFIX):
            return json.loads(line[len(RESULT_PREFIX):])
    raise RuntimeError(f"child {phase} failed ({result.returncode}):\n{result.stdout[-2000:]}\n{result.stderr[-4000:]}")


def _summary(runs: list[dict]) -> dict:
    keys = [k for k, v in runs[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    out = {}
    for key in keys:
        values = [float(run[key]) for run in runs if isinstance(run.get(key), (int, float))]
        if values:
            out[key] = {"min": round(min(values), 2), "median": round(statistics.median(values), 2),
                        "max": round(max(values), 2)}
    return out


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--child", help=argparse.SUPPRESS)
    parser.add_argument("--bundle", choices=("auto", "synthetic"), default="auto")
    parser.add_argument("--engine", type=Path, help="UCI binary for --bundle synthetic")
    parser.add_argument("--nnue", type=Path, help="optional separate NNUE for --bundle synthetic")
    parser.add_argument("--count", type=int, default=20000, help="synthetic puzzle count (default 20000)")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--skip-ui", action="store_true")
    parser.add_argument("--groups", default="core,engine,data,ui",
                        help="comma-separated subset of core,engine,data,ui,study_ui (default: all)")
    parser.add_argument("--xvfb", action="store_true", help="wrap UI runs in xvfb-run")
    parser.add_argument("--out", type=Path)
    parser.add_argument("extra", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.child:
        if args.child == "ui":
            _emit(child_ui(float(os.environ["PERF_T0"]), args.extra[0] if args.extra else "ui"))
        else:
            _emit(CHILDREN[args.child]())
        return 0

    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC)
    if args.bundle == "synthetic":
        if args.engine is None:
            parser.error("--bundle synthetic needs --engine")
        env["CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR"] = str(build_synthetic_bundle(args.engine, args.nnue, args.count))

    payload: dict[str, object] = {
        "commit": _git_sha(), "platform": platform.platform(), "machine": platform.machine(),
        "cpu_count": os.cpu_count(), "python": sys.version.split()[0], "bundle": args.bundle,
        "bundle_dir": env.get("CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR", "discovered"),
    }
    payload["importtime"] = _run_child("importtime", env)
    selected = {name.strip() for name in args.groups.split(",") if name.strip()}
    groups: dict[str, list[dict]] = {"core": [], "engine": [], "data": [], "study_ui": [], "ui_first_start": [], "ui_restart": []}
    for run in range(max(1, args.runs)):
        print(f"run {run + 1}/{args.runs}", file=sys.stderr)
        for name in ("core", "engine", "data", "study_ui"):
            if name in selected:
                groups[name].append(_run_child(name, env))
        if "ui" in selected and not args.skip_ui:
            with tempfile.TemporaryDirectory(prefix="cc_perf_ui_") as tmp:
                ui_env = dict(env, PERF_PROFILE_DIR=str(Path(tmp) / "profile"))
                groups["ui_first_start"].append(_run_child("ui", ui_env, "first_start", xvfb=args.xvfb))
                groups["ui_restart"].append(_run_child("ui", ui_env, "restart", xvfb=args.xvfb))
    payload["runs"] = {name: values for name, values in groups.items() if values}
    payload["summary"] = {name: _summary(values) for name, values in groups.items() if values}
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
