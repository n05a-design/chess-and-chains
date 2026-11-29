"""Run the headless application integration checks introduced in Order VII.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import uuid4

from chess_and_chains.application.commands import ApplicationBus, CommandContext, CommandId
from chess_and_chains.application.errors import ErrorCategory, SHUTDOWN_SEQUENCE, map_exception
from chess_and_chains.application.learning import TrainingCatalog, adaptive_queue
from chess_and_chains.application.learning_analytics import (
    LearningFilter,
    cohort_weakness_profile,
    compare_custom_periods,
)
from chess_and_chains.application.library import LibraryQuery, query_unified_library
from chess_and_chains.application.navigation import AppRoute, NavigationState, OpenIntent, WorkspaceArea
from chess_and_chains.application.study_tools import bento_points_for_opening_moves, build_position_summary
from chess_and_chains.application.viewmodels import build_dashboard_view
from chess_and_chains.chess import ChessGame, ChessRules, Color, GameStatus, Move, parse_fen
from chess_and_chains.chess.annotations import ArrowMark, MarkColor, SquareMark, parse_board_marks, update_board_marks
from chess_and_chains.chess.openings import OpeningExplorerView, OpeningMoveStat
from chess_and_chains.chess.positions import PositionDraft
from chess_and_chains.chess.study_pgn import parse_study_pgn
from chess_and_chains.engines.analysis import AnalysisRequest, AnalysisService
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.game.clock import GameClock, TimeControl
from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
from chess_and_chains.puzzles.training import (
    AttemptStatus,
    ChainKind,
    PuzzleKey,
    PuzzleSource,
    TrainingAttempt,
    TrainingChain,
    TrainingSession,
)
from chess_and_chains.storage import Database, StorageError
from chess_and_chains.storage.database import MIGRATIONS, SCHEMA_VERSION
from verify_connected_learning import ENGINE_HASH, offline, require, run_analysis
from verify_integration_gate import PACK_ID, PAYLOAD_SHA


def verify(
    directory: Path,
    registry: Path | None,
    engine_id: str | None,
    pack_dir: Path | None = None,
    *,
    strict: bool = False,
) -> dict:
    offline()
    if strict:
        require(registry is not None and registry.is_file(), "BLOCKED: --registry is required in strict mode.")
        require(bool(engine_id), "BLOCKED: --engine-id is required in strict mode.")
        require(pack_dir is not None and pack_dir.is_dir(), "BLOCKED: --pack-dir is required in strict mode.")
    checks: dict[str, object] = {"scope": "headless_integration", "strict": strict, "original_vii_e2e_coverage": "partial"}

    # VII01: Command bus & error mapping & shutdown order
    bus = ApplicationBus()
    bus.register(CommandId.PLAY_NEW, lambda ctx, payload=None: {"ok": True})
    require(bus.dispatch(CommandId.PLAY_NEW, CommandContext(confirmed=True)) == {"ok": True}, "CommandBus dispatch failed.")
    err_info = map_exception(StorageError("disk full"))
    require(err_info.category is ErrorCategory.STORAGE_FAILURE and len(SHUTDOWN_SEQUENCE) >= 3, "Error/shutdown contract failed.")
    checks["VII01_commands_and_errors"] = {"registered_enum_count": len(CommandId), "shutdown_steps": len(SHUTDOWN_SEQUENCE)}

    # VII03: Navigation & stale entity invalidation
    nav = NavigationState()
    route = AppRoute(WorkspaceArea.STUDY, OpenIntent.INSPECT, "study", "s-1")
    nav.open(route)
    require(nav.current.area is WorkspaceArea.STUDY, "Navigation transition failed.")
    changed = nav.invalidate_entity("study", "s-1")
    require(changed and nav.current.area is WorkspaceArea.PLAY, "Navigation invalidation failed.")
    checks["VII03_navigation"] = True

    with Database.open(directory / "local.sqlite") as db:
        db.save_game(ChessGame(), mode="human-vs-human")
        pos = db.save_position(PositionDraft.empty(), title="VII Pos")
        study = db.studies.create("VII Study", tags=("tactics",))
        study, added = db.studies.import_games(study, parse_study_pgn("1. e4 {[%cal Ge2e4] [%csl Rd4]} e5 *").games)
        db.repertoires.create("VII Rep", Color.WHITE)

        # VII02: Dashboard viewmodel
        dash = build_dashboard_view(db, active_game_label="Active")
        require(dash.recent_games.total_count == 1 and dash.recent_studies.total_count == 1, "Dashboard counts wrong.")
        checks["VII02_dashboard"] = True

        # VII04: Unified library
        page = query_unified_library(db, LibraryQuery())
        require(page.total_count == 4, f"Expected 4 library items, got {page.total_count}.")
        checks["VII04_unified_library"] = True

        # VII05: Chain eligibility & abort outcome
        demo = load_demo_pack()
        demo_keys = tuple(PuzzleKey(DEMO_PACK_ID, p.puzzle_id) for p in demo.puzzles[:2])
        demo_cat = TrainingCatalog(db, PackLibrary(directory / "packs")).resolve(demo_keys)
        base = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
        c1 = TrainingChain("c1", "c1.name", "c1.goal", (demo_keys[0],), kind=ChainKind.THEMATIC)
        c2 = TrainingChain("c2", "c2.name", "c2.goal", (demo_keys[1],), prerequisites=("c1",), kind=ChainKind.THEMATIC)
        db.save_training_chain(c1, demo_cat)
        db.save_training_chain(c2, demo_cat)
        elig = db.chain_eligibility("c2")
        require(elig.status == "blocked" and elig.missing_prerequisites == ("c1",), "Chain prerequisite check failed.")
        sess = c1.open(demo_cat)
        sess.start_next(base + timedelta(days=5))
        cp = sess.checkpoint()
        rev = db.save_training_checkpoint(cp, expected_revision=0, hint_stage=0, catalog=demo_cat)
        db.abort_training_session("c1", expected_revision=rev, session_id=cp.session_id, aborted_at=base + timedelta(days=5))
        outcomes = db.training_session_outcomes(chain_id="c1")
        require(len(outcomes) == 1 and outcomes[0].outcome == "aborted", "Aborted session outcome not persisted.")
        checks["VII05_chain_lifecycle"] = True

        # VII06: Cohort & period analytics
        attempts = [
            TrainingAttempt("a1", PuzzleKey("p", "1"), base, AttemptStatus.SOLVED, themes=("fork",), rating=1250),
            TrainingAttempt("a2", PuzzleKey("p", "1"), base + timedelta(days=5), AttemptStatus.SOLVED, mistakes=1, themes=("fork",), rating=1250),
            TrainingAttempt("a3", PuzzleKey("p", "2"), base + timedelta(days=5), AttemptStatus.REVEALED, themes=("pin",), rating=1450),
        ]
        cohorts = cohort_weakness_profile(attempts)
        comp = compare_custom_periods(
            attempts,
            previous_start=base,
            current_start=base + timedelta(days=4),
            current_end=base + timedelta(days=7),
            learning_filter=LearningFilter(source=PuzzleSource.CATALOG),
            outcomes=outcomes,
        )
        require(len(cohorts) >= 2 and comp.current.performance.first_tasks == 1 and comp.current_chains.aborted == 1, "Analytics mismatch.")
        checks["VII06_analytics"] = True

        # VII08: Study board marks
        game = db.studies.load_game(added[0])
        child = game.mainline()[0]
        marks = parse_board_marks(child.annotations[0].text)
        require(marks.arrows == (ArrowMark(MarkColor.GREEN, "e2", "e4"),) and marks.squares == (SquareMark(MarkColor.RED, "d4"),), "Marks parse failed.")
        updated_text = update_board_marks(child.annotations[0].text, (ArrowMark(MarkColor.BLUE, "d2", "d4"),), ())
        require("[%cal Bd2d4]" in updated_text, "Marks update failed.")
        checks["VII08_board_marks"] = True

        # VII09: Study game search
        found = db.studies.search_games(text="VII Study")
        require(len(found) == 1 and found[0].game_id == added[0], "Study game search failed.")
        checks["VII09_study_search"] = True

        # VII10: Core rules & clock
        rules = ChessRules()
        mate_state = parse_fen("6k1/6Q1/6K1/8/8/8/8/8 b - - 150 100")
        require(ChessGame(mate_state).outcome().status is GameStatus.CHECKMATE, "Mate priority over 75-move failed.")
        clock = GameClock(TimeControl(60_000, 2_000), Color.WHITE)
        clock.resume(1_000_000_000)
        clock.pause(5_000_000_000)
        require(clock.reading(99_000_000_000).remaining_ns(Color.WHITE) == 56_000_000_000, "GameClock pause failed.")
        checks["VII10_core_rules_and_clock"] = True

        # VII11: Bento integration contract
        summary = build_position_summary(pos)
        explorer = OpeningExplorerView("start", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", (), "all", "white", 16, 2, 2,
                                       (OpeningMoveStat("e2e4", "e4", "t1", 2, 1, 1, 0, 0, 1.0, 2, 0, (), ()),
                                        OpeningMoveStat("d2d4", "d4", "t2", 0, 0, 0, 0, 0, None, 0, 1, (), ())), (), ())
        pts = bento_points_for_opening_moves(explorer)
        require(summary.title == "VII Pos" and pts[1].value is None, "Bento DTO contract failed.")
        checks["VII11_bento_contract"] = True

        # VII14: Real Stockfish 19 analysis on study node
        if registry is not None and engine_id is not None:
            with closing(sqlite3.connect(f"{registry.resolve().as_uri()}?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(directory / "registry.sqlite")) as target:
                    source.backup(target)
            config = EngineRegistry(directory / "registry.sqlite").verified_configuration(engine_id)
            require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH, "Unexpected engine identity.")
            service = AnalysisService(config, engine_id=config.session_reference(), cache_path=directory / "analysis.sqlite")
            path = game.path(child.node_id)
            progress = run_analysis(service, AnalysisRequest(str(uuid4()), path.initial_fen, path.moves, movetime_ms=120, multipv=1))
            require(progress.results and progress.results[0].lines and progress.results[0].lines[0].moves, "Real Stockfish 19 returned no PV.")
            checks["VII14_stockfish_real"] = {"engine": config.session_reference(), "pv_head": progress.results[0].lines[0].moves[0].to_uci()}
        else:
            checks["VII14_stockfish_real"] = "SKIPPED"

        # VII07 & VII15: Real lichess-core-20k adaptive queue (reported separately)
        if pack_dir is not None:
            lib = PackLibrary(pack_dir)
            pack = lib.open_catalog(PACK_ID)
            if strict:
                require(pack.manifest.sha256 == PAYLOAD_SHA, "Unexpected Lichess core pack identity.")
            pack_cat = pack.catalog
            total_20k = len(pack_cat.select().ids)
            require(total_20k == 20000, f"Expected 20000 puzzles in {PACK_ID}, got {total_20k}.")
            checks["VII15_lichess_20k_catalog"] = {"pack_id": PACK_ID, "count": total_20k}
            catalog = TrainingCatalog(db, lib)
            queue = adaptive_queue(catalog, as_of=base + timedelta(days=6), limit=5, pack_ids=(PACK_ID,), include_personal=False)
            require(len(queue.items) == 5, "Adaptive queue did not return 5 puzzles.")
            checks["VII07_adaptive_queue"] = {"queued": len(queue.items), "seed": queue.seed}
        else:
            checks["VII15_lichess_20k_catalog"] = "SKIPPED"
            checks["VII07_adaptive_queue"] = "SKIPPED"

    # VII12: V1 -> V15 migration & backup/restore
    v1_path = directory / "v1.sqlite"
    with closing(sqlite3.connect(v1_path)) as conn:
        conn.executescript(MIGRATIONS[0][1])
        conn.execute(
            "INSERT INTO games (created_utc, initial_fen, moves_uci, pgn, result, mode) "
            "VALUES ('2026-01-01T00:00:00Z', 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', '', '*', '*', 'human-vs-human')"
        )
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
    with closing(Database.open(v1_path)) as migrated:
        ver = migrated._conn.execute("PRAGMA user_version").fetchone()[0]
        require(ver == SCHEMA_VERSION == 15, f"Expected V15, got {ver}.")
        migrated.backup(directory / "v15_backup.sqlite")
    with closing(Database.open(directory / "restored.sqlite")) as restored:
        restored.restore(directory / "v15_backup.sqlite")
        require(len(restored.game_summaries()) == 1, "V15 restore failed.")
    checks["VII12_v1_to_v15_migration"] = True

    # VII13 & VII16 (reported separately)
    from ci_tests import GUI_GROUPS, SUITES
    require({m for g in GUI_GROUPS.values() for m in g} == set(SUITES["gui"]), "GUI_GROUPS mismatch.")
    checks["VII13_gui_sharding"] = {k: list(v) for k, v in GUI_GROUPS.items()}
    checks["VII16_offline_network_blocked"] = True
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--engine-id")
    parser.add_argument("--pack-dir", type=Path)
    parser.add_argument("--strict", action="store_true", help="Fail if Stockfish registry or Lichess pack is missing.")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        report = verify(Path(folder), args.registry, args.engine_id, args.pack_dir, strict=args.strict)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
